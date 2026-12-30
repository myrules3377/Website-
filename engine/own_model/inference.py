"""Inference helpers for integrity-checked project-owned checkpoints."""
from __future__ import annotations
import hashlib
import json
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
    model_dir = model_dir.resolve()
    manifest_path = model_dir / "model-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("training_origin") != "random_initialization":
        raise ValueError("Checkpoint is not declared as trained from random initialization")
    checkpoint_meta = manifest.get("checkpoint", {})
    checkpoint_name, expected_hash = checkpoint_meta.get("file"), checkpoint_meta.get("sha256")
    if not isinstance(checkpoint_name, str) or not isinstance(expected_hash, str):
        raise ValueError("Manifest does not identify a checkpoint and SHA-256 hash")
    checkpoint_path = (model_dir / checkpoint_name).resolve()
    if model_dir not in checkpoint_path.parents or not checkpoint_path.is_file() or checkpoint_path.is_symlink():
        raise ValueError("Checkpoint path is missing or outside the model directory")
    actual_hash = hashlib.sha256(checkpoint_path.read_bytes()).hexdigest()
    if actual_hash != expected_hash:
        raise ValueError("Checkpoint SHA-256 does not match the model manifest")
    checkpoint = torch.load(checkpoint_path, map_location=device, weights_only=True)
    config = checkpoint.get("config")
    if not isinstance(config, dict) or config.get("architecture") != manifest.get("architecture"):
        raise ValueError("Checkpoint architecture does not match the manifest")
    manifest_config = manifest.get("model_config")
    if isinstance(manifest_config, dict) and manifest_config != config:
        raise ValueError("Checkpoint model configuration does not match the manifest")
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
    tokenizer_spec = manifest.get("tokenizer")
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
                  max_new_tokens: int = 128, temperature: float = 0.8, top_k: int = 40) -> str:
    if max_new_tokens < 1 or max_new_tokens > 2048:
        raise ValueError("max_new_tokens must be between 1 and 2048")
    if temperature <= 0:
        raise ValueError("temperature must be greater than zero")
    device = next(model.parameters()).device
    tokens = tokenizer.encode(prompt)
    # The tokenizer appends EOS for training; generation prompts must end
    # at the user text so the model predicts the next continuation token.
    if tokens and tokens[-1] == tokenizer.eos_id:
        tokens = tokens[:-1]
    if not tokens:
        tokens = [tokenizer.bos_id]
    generated = torch.tensor([tokens[-model.config["context_length"]:]], dtype=torch.long, device=device)
    cache = None
    for _ in range(max_new_tokens):
        # Prefill once; subsequent calls process only fresh tokens with cached K/V.
        if cache is None:
            logits, _, cache = model(generated, use_cache=True)
        elif cache[0][0].shape[2] >= model.config["context_length"]:
            # Re-prefill a rolling window; this bounds cache memory.
            generated = generated[:, -model.config["context_length"]:]
            logits, _, cache = model(generated, use_cache=True)
        else:
            logits, _, cache = model(generated[:, -1:], past_key_values=cache, use_cache=True)
        next_logits = logits[:, -1, :] / temperature
        if top_k > 0:
            k = min(top_k, next_logits.size(-1))
            threshold = torch.topk(next_logits, k).values[:, -1, None]
            next_logits = next_logits.masked_fill(next_logits < threshold, float("-inf"))
        next_token = torch.multinomial(torch.softmax(next_logits, dim=-1), num_samples=1)
        generated = torch.cat((generated, next_token), dim=1)
        if int(next_token.item()) == tokenizer.eos_id:
            break
    return tokenizer.decode(generated[0].tolist())
