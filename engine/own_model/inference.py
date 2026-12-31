"""Inference helpers for integrity-checked project-owned checkpoints."""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import torch
from .model import SmallCausalLM
from .tokenizer import ByteBPETokenizer, ByteTokenizer


def _load_tokenizer(spec: dict | None):
    if not isinstance(spec, dict):
        return ByteTokenizer()
    kind = spec.get("type")
    if kind == "byte-bpe-v1":
        return ByteBPETokenizer.from_dict(spec)
    if kind == "utf8-byte-v1":
        return ByteTokenizer(
            pad_id=int(spec.get("pad_id", 256)),
            bos_id=int(spec.get("bos_id", 257)),
            eos_id=int(spec.get("eos_id", 258)),
            vocab_size=int(spec.get("vocab_size", 259)),
        )
    raise ValueError(f"Unsupported tokenizer format: {kind}")


def quantize_model_for_cpu(model: SmallCausalLM):
    """Apply dynamic INT8 quantization to Linear layers for optional CPU inference."""
    if next(model.parameters()).device.type != "cpu":
        raise ValueError("Dynamic INT8 quantization is supported here only for CPU models")
    quantized = torch.ao.quantization.quantize_dynamic(
        model, {torch.nn.Linear}, dtype=torch.qint8, inplace=False
    )
    return quantized


def load_owned_model(model_dir: Path, device: str = "cpu", *, quantize: bool = False):
    requested_dir = Path(model_dir)
    if requested_dir.is_symlink() or not requested_dir.is_dir():
        raise ValueError("Model directory must be a regular directory and must not be a symbolic link")
    model_dir = requested_dir.resolve(strict=True)
    manifest_path = model_dir / "model-manifest.json"
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ValueError("Model manifest must be a regular file")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError("Model manifest must be a JSON object")
    if manifest.get("training_origin") != "random_initialization":
        raise ValueError("Checkpoint is not declared as trained from random initialization")
    checkpoint_meta = manifest.get("checkpoint")
    if not isinstance(checkpoint_meta, dict):
        raise ValueError("Manifest checkpoint metadata must be a JSON object")
    checkpoint_name, expected_hash = checkpoint_meta.get("file"), checkpoint_meta.get("sha256")
    if checkpoint_name != "checkpoint.pt":
        raise ValueError("Manifest must reference the fixed checkpoint.pt filename")
    if not isinstance(expected_hash, str) or len(expected_hash) != 64 or any(
        char not in "0123456789abcdef" for char in expected_hash
    ):
        raise ValueError("Manifest checkpoint SHA-256 must be 64 lowercase hexadecimal characters")
    candidate_path = model_dir / checkpoint_name
    if candidate_path.is_symlink():
        raise ValueError("Checkpoint path must not be a symbolic link")
    checkpoint_path = candidate_path.resolve(strict=True)
    if model_dir not in checkpoint_path.parents or not checkpoint_path.is_file():
        raise ValueError("Checkpoint path is missing or outside the model directory")
    actual_hash = hashlib.sha256(checkpoint_path.read_bytes()).hexdigest()
    if actual_hash != expected_hash:
        raise ValueError("Checkpoint SHA-256 does not match the model manifest")
    checkpoint = torch.load(checkpoint_path, map_location=device, weights_only=True)
    if not isinstance(checkpoint, dict):
        raise ValueError("Checkpoint payload must be a dictionary")
    config = checkpoint.get("config")
    if not isinstance(config, dict) or config.get("architecture") != manifest.get("architecture"):
        raise ValueError("Checkpoint architecture does not match the manifest")
    if not isinstance(checkpoint.get("model_state"), dict) or not checkpoint["model_state"]:
        raise ValueError("Checkpoint model_state must be a non-empty state dictionary")
    model_state = checkpoint["model_state"]
    if not all(torch.is_tensor(value) for value in model_state.values()):
        raise ValueError("Checkpoint model_state values must all be tensors")
    if not all(
        bool(torch.isfinite(value).all().item())
        for value in model_state.values()
        if value.is_floating_point() or value.is_complex()
    ):
        raise ValueError("Checkpoint model_state contains NaN or infinite weights")
    manifest_config = manifest.get("model_config")
    if manifest_config is not None and (
        not isinstance(manifest_config, dict) or manifest_config != config
    ):
        raise ValueError("Checkpoint model configuration does not match the manifest")
    required_dimensions = ("vocab_size", "context_length", "width", "layers", "heads")
    for key in required_dimensions:
        value = config.get(key)
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise ValueError(f"Checkpoint {key} must be a positive integer")
    heads = config["heads"]
    width = config["width"]
    kv_heads = config.get("kv_heads", heads)
    if not isinstance(kv_heads, int) or isinstance(kv_heads, bool) or kv_heads <= 0 or heads % kv_heads:
        raise ValueError("Checkpoint kv_heads must be a positive divisor of heads")
    if width % heads:
        raise ValueError("Checkpoint width must be divisible by heads")
    dropout = config.get("dropout", 0.0)
    if (
        not isinstance(dropout, (int, float)) or isinstance(dropout, bool)
        or not math.isfinite(float(dropout)) or not 0.0 <= float(dropout) < 1.0
    ):
        raise ValueError("Checkpoint dropout must be a finite numeric value in [0, 1)")
    if config.get("position_encoding", "learned_absolute") not in {"rope", "learned_absolute"}:
        raise ValueError("Checkpoint position_encoding is unsupported")
    if config.get("normalization", "pre_layer_norm") not in {"pre_layer_norm", "rms_norm"}:
        raise ValueError("Checkpoint normalization is unsupported")
    if config.get("feed_forward_type", "gelu") not in {"gelu", "swiglu"}:
        raise ValueError("Checkpoint feed_forward_type is unsupported")
    # Old v1 checkpoints did not record a position_encoding field.
    position_encoding = config.get("position_encoding", "learned_absolute")
    model = SmallCausalLM(
        vocab_size=int(config["vocab_size"]), context_length=int(config["context_length"]),
        width=int(config["width"]), layers=int(config["layers"]), heads=int(config["heads"]),
        dropout=float(config.get("dropout", 0.0)), position_encoding=position_encoding,
        kv_heads=int(config.get("kv_heads", int(config["heads"]))),
        normalization=str(config.get("normalization", "pre_layer_norm")),
        feed_forward_type=str(config.get("feed_forward_type", "gelu")),
    ).to(device)
    model.load_state_dict(checkpoint["model_state"])
    if quantize:
        if torch.device(device).type != "cpu":
            raise ValueError("quantize=True is available only with device='cpu'")
        model = quantize_model_for_cpu(model)
    tokenizer_path = model_dir / "tokenizer.json"
    tokenizer_spec = manifest.get("tokenizer")
    if tokenizer_path.exists() or tokenizer_path.is_symlink():
        if tokenizer_path.is_symlink() or not tokenizer_path.is_file():
            raise ValueError("Tokenizer metadata must be a regular tokenizer.json file")
        tokenizer_file_spec = json.loads(tokenizer_path.read_text(encoding="utf-8"))
        if tokenizer_file_spec != tokenizer_spec:
            raise ValueError("Manifest tokenizer does not match tokenizer.json")
    # Legacy V1 bundles kept the tokenizer only in the manifest.
    tokenizer = _load_tokenizer(tokenizer_spec)
    if tokenizer.vocab_size != model.config["vocab_size"]:
        raise ValueError("Tokenizer vocabulary does not match model embedding vocabulary")
    expected_tokenizer_hash = manifest.get("tokenizer_sha256")
    if expected_tokenizer_hash is not None:
        actual_tokenizer_hash = hashlib.sha256(
            json.dumps(tokenizer.to_dict(), ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest()
        if actual_tokenizer_hash != expected_tokenizer_hash:
            raise ValueError("Tokenizer SHA-256 does not match the model manifest")
    model.eval()
    return model, tokenizer, manifest


@torch.inference_mode()
def generate_text(model: SmallCausalLM, tokenizer, prompt: str, *,
                  max_new_tokens: int = 128, temperature: float = 0.8, top_k: int = 40,
                  do_sample: bool = True, repetition_penalty: float = 1.0,
                  return_stats: bool = False):
    """Generate with cached attention and a list-backed token history.

    Greedy decoding avoids sampling overhead. Keeping history in a Python list
    avoids copying the entire prefix tensor after every generated token.
    """
    if max_new_tokens < 1 or max_new_tokens > 2048:
        raise ValueError("max_new_tokens must be between 1 and 2048")
    if temperature <= 0:
        raise ValueError("temperature must be greater than zero")
    if top_k < 0 or top_k > model.config["vocab_size"]:
        raise ValueError("top_k must be between zero and the model vocabulary size")
    if repetition_penalty < 1.0 or repetition_penalty > 2.0:
        raise ValueError("repetition_penalty must be between 1.0 and 2.0")
    device = next(model.parameters()).device
    tokens = tokenizer.encode(prompt)
    if tokens and tokens[-1] == tokenizer.eos_id:
        tokens = tokens[:-1]
    if not tokens:
        tokens = [tokenizer.bos_id]
    context_limit = model.config["context_length"]
    output_tokens = list(tokens)
    generated_token_ids: list[int] = []
    history = list(tokens[-context_limit:])
    input_ids = torch.tensor([history], dtype=torch.long, device=device)
    cache = None
    for _ in range(max_new_tokens):
        # Prefill once; each later iteration feeds only the newest token.
        if cache is None:
            logits, _, cache = model(input_ids, use_cache=True)
        elif cache[0][0].shape[2] >= context_limit:
            # Re-prefill only when the cache reaches the fixed context limit.
            history = history[-context_limit:]
            input_ids = torch.tensor([history], dtype=torch.long, device=device)
            logits, _, cache = model(input_ids, use_cache=True)
        else:
            input_ids = torch.tensor([[history[-1]]], dtype=torch.long, device=device)
            logits, _, cache = model(input_ids, past_key_values=cache, use_cache=True)
        next_logits = logits[:, -1, :]
        if repetition_penalty > 1.0:
            seen = torch.tensor(sorted(set(history)), dtype=torch.long, device=device)
            seen_logits = next_logits[0, seen]
            next_logits[0, seen] = torch.where(
                seen_logits < 0, seen_logits * repetition_penalty,
                seen_logits / repetition_penalty,
            )
        if do_sample:
            next_logits = next_logits / temperature
            if top_k > 0:
                k = min(top_k, next_logits.size(-1))
                threshold = torch.topk(next_logits, k).values[:, -1, None]
                next_logits = next_logits.masked_fill(next_logits < threshold, float("-inf"))
            next_token = torch.multinomial(torch.softmax(next_logits, dim=-1), num_samples=1)
        else:
            next_token = torch.argmax(next_logits, dim=-1, keepdim=True)
        next_token_id = int(next_token.item())
        history.append(next_token_id)
        output_tokens.append(next_token_id)
        generated_token_ids.append(next_token_id)
        if next_token_id == tokenizer.eos_id:
            break
    decoded = tokenizer.decode(output_tokens)
    if return_stats:
        return {"text": decoded, "generated_tokens": len(generated_token_ids)}
    return decoded


@torch.inference_mode()
def generate_deliberate_answer(model: SmallCausalLM, tokenizer, prompt: str, *,
                               max_new_tokens: int = 192) -> dict:
    """Two-pass private draft/review inference; returns only the reviewed response.

    This uses additional inference compute but is not a formal proof checker.
    The checkpoint must have been trained to follow structured reasoning prompts
    for the extra pass to improve answer quality.
    """
    if max_new_tokens < 16 or max_new_tokens > 512:
        raise ValueError("Deep reasoning max_new_tokens must be between 16 and 512")
    from .reasoning_tools import solve_structured_reasoning
    tool_result = solve_structured_reasoning(prompt)
    if tool_result is not None:
        return {
            "output": tool_result["output"],
            "reasoning_passes": 0,
            "draft_kept_private": True,
            "reasoning_method": tool_result["method"],
            "tool_verified": True,
            "tool_category": tool_result["category"],
        }
    draft_prompt = (
        "Solve the user's task carefully. Identify the goal, relevant facts, constraints, "
        "and a short sequence of steps. Check calculations and implications before answering. "
        "Write a concise reasoning summary and a line beginning 'Final answer:'. "
        "Do not invent facts.\n\nTask:\n" + prompt + "\n\nReasoning summary:"
    )
    draft = generate_text(
        model, tokenizer, draft_prompt, max_new_tokens=max_new_tokens,
        temperature=1.0, top_k=1, do_sample=False, repetition_penalty=1.02,
    )
    draft_completion = draft[len(draft_prompt):].strip() if draft.startswith(draft_prompt) else draft.strip()
    review_prompt = (
        "You are reviewing a draft answer. Independently check whether it answers the task, "
        "follows every stated constraint, and contains correct calculations or logic. "
        "Fix errors rather than repeating them. Return a concise user-facing explanation "
        "and finish with 'Final answer:'. Do not mention this review process.\n\n"
        f"Original task:\n{prompt}\n\nDraft to check:\n{draft_completion}\n\n"
        "Reviewed response:"
    )
    reviewed = generate_text(
        model, tokenizer, review_prompt, max_new_tokens=max_new_tokens,
        temperature=1.0, top_k=1, do_sample=False, repetition_penalty=1.05,
    )
    if reviewed.startswith(review_prompt):
        reviewed = reviewed[len(review_prompt):].lstrip()
    prefix = "Reviewed response:"
    if reviewed.startswith(prefix):
        reviewed = reviewed[len(prefix):].lstrip()
    review_fallback_used = not bool(reviewed.strip())
    if review_fallback_used:
        reviewed = (
            "I couldn't generate a reliable response from the local model checkpoint. "
            "Try a shorter prompt or a supported Deep local reasoning task."
        )
    return {
        "output": reviewed, "reasoning_passes": 2, "draft_kept_private": True,
        "reasoning_method": "local-model-draft-review",
        "tool_verified": False, "tool_category": None,
        "review_fallback_used": review_fallback_used,
    }

