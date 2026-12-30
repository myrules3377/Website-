"""Reproducible starter training loop for the original model.

Dataset: UTF-8 JSONL, one object per line: {"text": "..."}.
Only use data you created or datasets whose licence permits the intended use.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    import torch
    import torch.nn.functional as F
except ImportError as exc:  # pragma: no cover - optional dependency
    raise SystemExit("PyTorch missing. Install with: pip install -r engine/requirements-training.txt") from exc

from .model import SmallCausalLM
from .tokenizer import ByteBPETokenizer, ByteTokenizer


def load_texts(path: Path, *, require_provenance: bool = False) -> list[str]:
    texts: list[str] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON on line {line_number}") from exc
        if not isinstance(item, dict) or not isinstance(item.get("text"), str) or not item["text"].strip():
            raise ValueError(f"Line {line_number} must contain a non-empty string field named text")
        if require_provenance and not all(
            isinstance(item.get(field), str) and item[field].strip()
            for field in ("source", "license")
        ):
            raise ValueError(f"Line {line_number} must include non-empty source and license provenance")
        texts.append(item["text"])
    if not texts:
        raise ValueError("Dataset contains no training examples")
    return texts



def provenance_summary(path: Path) -> dict:
    sources, licenses = set(), set()
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        item = json.loads(line)
        if not isinstance(item, dict) or not all(
            isinstance(item.get(field), str) and item[field].strip()
            for field in ("source", "license")
        ):
            raise ValueError(f"Line {line_number} must include non-empty source and license provenance")
        sources.add(item["source"].strip())
        licenses.add(item["license"].strip())
    return {"distinct_sources": len(sources), "source_names": sorted(sources),
            "license_declarations": sorted(licenses)}



def capture_rng_state(device: torch.device) -> dict:
    """Capture CPU, Python and optional CUDA RNG state for reproducible resume."""
    python_state = random.getstate()
    state = {
        "torch_cpu": torch.get_rng_state(),
        "python": [python_state[0], list(python_state[1]), python_state[2]],
    }
    if device.type == "cuda":
        state["torch_cuda"] = torch.cuda.get_rng_state_all()
    return state


def restore_rng_state(state: dict | None, device: torch.device) -> bool:
    """Restore saved RNG streams. Returns False for legacy checkpoints."""
    if not isinstance(state, dict):
        return False
    cpu_state = state.get("torch_cpu")
    python_state = state.get("python")
    if not isinstance(cpu_state, torch.Tensor) or not isinstance(python_state, list) or len(python_state) != 3:
        return False
    torch.set_rng_state(cpu_state.cpu())
    random.setstate((int(python_state[0]), tuple(int(value) for value in python_state[1]), python_state[2]))
    if device.type == "cuda" and isinstance(state.get("torch_cuda"), list):
        torch.cuda.set_rng_state_all(state["torch_cuda"])
    return True


def file_sha256(path: Path) -> str:
    """Return a stable digest so training runs can identify their exact data inputs."""
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def train_accumulated_step(
    model: SmallCausalLM,
    optimizer: torch.optim.Optimizer,
    tokens: list[int],
    *,
    context: int,
    micro_batch_size: int,
    accumulation_steps: int,
    device: torch.device,
) -> float:
    """Perform one optimizer step using multiple memory-bounded micro-batches."""
    if micro_batch_size <= 0 or accumulation_steps <= 0:
        raise ValueError("Batch size and accumulation steps must be positive")
    model.train()
    optimizer.zero_grad(set_to_none=True)
    accumulated_loss = 0.0
    for _ in range(accumulation_steps):
        inputs, targets = make_batches(tokens, context, micro_batch_size, device)
        _, loss = model(inputs, targets)
        (loss / accumulation_steps).backward()
        accumulated_loss += float(loss.detach().item())
    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
    optimizer.step()
    return accumulated_loss / accumulation_steps


def make_batches(tokens: list[int], context: int, batch_size: int, device: torch.device):
    if len(tokens) < context + 2:
        raise ValueError(f"Dataset needs at least {context + 2} tokens; found {len(tokens)}")
    starts = torch.randint(0, len(tokens) - context - 1, (batch_size,))
    x = torch.stack([torch.tensor(tokens[i : i + context], dtype=torch.long) for i in starts.tolist()])
    y = torch.stack([torch.tensor(tokens[i + 1 : i + context + 1], dtype=torch.long) for i in starts.tolist()])
    return x.to(device), y.to(device)



@torch.inference_mode()
def measure_validation_loss(texts: list[str], model: SmallCausalLM, tokenizer: ByteTokenizer, device: torch.device) -> dict:
    model.eval()
    total_loss = 0.0
    total_tokens = 0
    context = int(model.config["context_length"])
    for text in texts:
        tokens = tokenizer.encode(text)
        for start in range(0, max(1, len(tokens) - 1), context):
            segment = tokens[start : start + context + 1]
            if len(segment) < 2:
                continue
            inputs = torch.tensor([segment[:-1]], dtype=torch.long, device=device)
            targets = torch.tensor([segment[1:]], dtype=torch.long, device=device)
            logits, _ = model(inputs)
            loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), targets.reshape(-1), reduction="sum")
            total_loss += float(loss.item())
            total_tokens += len(segment) - 1
    if total_tokens == 0:
        raise ValueError("Validation corpus contains no scoreable tokens.")
    average = total_loss / total_tokens
    return {"examples": len(texts), "tokens_scored": total_tokens, "average_cross_entropy": average}



def main() -> int:
    parser = argparse.ArgumentParser(description="Train a small original coding language model from random initialization.")
    parser.add_argument("--data", required=True, type=Path, help="Licensed/user-created training JSONL dataset")
    parser.add_argument("--validation-data", required=True, type=Path,
                        help="Independent held-out validation JSONL with source/license provenance")
    parser.add_argument("--output", type=Path, default=Path("models/own-model"))
    parser.add_argument("--resume-from", type=Path, help="Resume model and optimizer state from an existing checkpoint.")
    parser.add_argument("--steps", type=int, default=1000)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument(
        "--gradient-accumulation-steps", type=int, default=1,
        help="Accumulate gradients across micro-batches to increase effective batch size with lower peak memory.",
    )
    parser.add_argument("--context", type=int, default=512)
    parser.add_argument("--width", type=int, default=128)
    parser.add_argument("--layers", type=int, default=4)
    parser.add_argument("--heads", type=int, default=4)
    parser.add_argument("--learning-rate", type=float, default=3e-4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    parser.add_argument("--tokenizer-type", choices=["byte", "bpe"], default="byte",
                        help="Use lossless UTF-8 byte tokens or train a corpus-specific byte-level BPE vocabulary.")
    parser.add_argument("--tokenizer-merges", type=int, default=1000,
                        help="Maximum BPE merges when --tokenizer-type=bpe.")
    parser.add_argument("--position-encoding", choices=["rope", "learned_absolute"], default="rope",
                        help="RoPE is the default scalable positional method; learned_absolute is for legacy checkpoint compatibility.")
    parser.add_argument("--kv-heads", type=int, default=0,
                        help="Grouped-query attention K/V heads; defaults to half the query heads (minimum one).")
    parser.add_argument("--normalization", choices=["pre_layer_norm", "rms_norm"], default="rms_norm")
    parser.add_argument("--feed-forward-type", choices=["gelu", "swiglu"], default="swiglu")
    parser.add_argument("--dataset-source", required=True, help="Human-readable provenance/licence note")
    args = parser.parse_args()
    if min(args.steps, args.batch_size, args.context, args.width, args.layers, args.heads, args.gradient_accumulation_steps) <= 0:
        parser.error("Training dimensions and steps must be positive")
    if args.width % args.heads:
        parser.error("--width must be divisible by --heads")
    selected_kv_heads = max(1, args.heads // 2) if args.kv_heads == 0 else args.kv_heads
    if selected_kv_heads <= 0 or args.heads % selected_kv_heads:
        parser.error("--kv-heads must be a positive divisor of --heads")

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = torch.device("cuda" if args.device == "auto" and torch.cuda.is_available() else ("cpu" if args.device == "auto" else args.device))
    if device.type == "cuda" and not torch.cuda.is_available():
        parser.error("CUDA requested but unavailable")

    texts = load_texts(args.data, require_provenance=True)
    validation_texts = load_texts(args.validation_data, require_provenance=True)
    if validation_texts is not None and {text.strip() for text in texts}.intersection(text.strip() for text in validation_texts):
        parser.error("Training and validation datasets contain identical examples; use disjoint splits.")
    if args.tokenizer_merges < 0:
        parser.error("--tokenizer-merges must be non-negative")
    tokenizer = (ByteTokenizer() if args.tokenizer_type == "byte"
                 else ByteBPETokenizer.train(texts, num_merges=args.tokenizer_merges))
    tokens = [token for text in texts for token in tokenizer.encode(text)]
    model = SmallCausalLM(
        vocab_size=tokenizer.vocab_size, context_length=args.context,
        width=args.width, layers=args.layers, heads=args.heads,
        position_encoding=args.position_encoding,
        kv_heads=selected_kv_heads,
        normalization=args.normalization,
        feed_forward_type=args.feed_forward_type,
    ).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate)
    training_data_sha256 = file_sha256(args.data)
    tokenizer_sha256 = hashlib.sha256(
        json.dumps(tokenizer.to_dict(), ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()
    starting_step = 0
    rng_state_restored = False
    if args.resume_from:
        resume_path = args.resume_from.resolve()
        if not resume_path.is_file() or resume_path.is_symlink():
            parser.error("--resume-from must point to a regular checkpoint file")
        resumed = torch.load(resume_path, map_location=device, weights_only=True)
        saved_config = resumed.get("config")
        if not isinstance(saved_config, dict):
            parser.error("Resume checkpoint is missing a valid model configuration.")
        # V1/V2 checkpoints predate explicit GQA/FFN config fields. Interpret
        # those omissions as the original full-MHA + LayerNorm + GELU layout.
        normalized_saved_config = dict(saved_config)
        if "kv_heads" not in normalized_saved_config and "heads" in normalized_saved_config:
            normalized_saved_config["kv_heads"] = normalized_saved_config["heads"]
        normalized_saved_config.setdefault("normalization", "pre_layer_norm")
        normalized_saved_config.setdefault("feed_forward_type", "gelu")
        if "position_encoding" not in normalized_saved_config:
            normalized_saved_config["position_encoding"] = (
                "learned_absolute" if str(normalized_saved_config.get("architecture", "")).endswith("v1")
                else model.config["position_encoding"]
            )
        if normalized_saved_config != model.config:
            parser.error("Resume checkpoint model configuration does not match requested dimensions/architecture.")
        if "model_state" not in resumed or "optimizer_state" not in resumed:
            parser.error("Resume checkpoint must contain model_state and optimizer_state.")
        if resumed.get("training_data_sha256") != training_data_sha256:
            parser.error("Resume checkpoint training dataset fingerprint does not match --data.")
        saved_tokenizer_sha256 = resumed.get("tokenizer_sha256")
        if saved_tokenizer_sha256 is not None and saved_tokenizer_sha256 != tokenizer_sha256:
            parser.error("Resume checkpoint tokenizer fingerprint does not match the current tokenizer.")
        if saved_tokenizer_sha256 is None and args.tokenizer_type != "byte":
            parser.error("Legacy checkpoints without a tokenizer fingerprint can only resume with --tokenizer-type=byte.")
        model.load_state_dict(resumed["model_state"])
        optimizer.load_state_dict(resumed["optimizer_state"])
        rng_state_restored = restore_rng_state(resumed.get("rng_state"), device)
        starting_step = int(resumed.get("step", 0))
        if starting_step < 0:
            parser.error("Resume checkpoint contains an invalid step.")
        print(f"Resuming from optimizer step {starting_step}; rng_state_restored={rng_state_restored}")
    for step in range(starting_step + 1, starting_step + args.steps + 1):
        mean_loss = train_accumulated_step(
            model, optimizer, tokens, context=args.context,
            micro_batch_size=args.batch_size,
            accumulation_steps=args.gradient_accumulation_steps, device=device,
        )
        if step == 1 or step % max(1, args.steps // 20) == 0:
            effective_batch = args.batch_size * args.gradient_accumulation_steps
            print(f"step={step}/{args.steps} loss={mean_loss:.4f} effective_batch={effective_batch} device={device}")

    validation = measure_validation_loss(validation_texts, model, tokenizer, device) if validation_texts else None
    args.output.mkdir(parents=True, exist_ok=True)
    checkpoint = args.output / "checkpoint.pt"
    temporary_checkpoint = checkpoint.with_suffix(".pt.tmp")
    torch.save({
        "model_state": model.state_dict(),
        "optimizer_state": optimizer.state_dict(),
        "config": model.config,
        "step": starting_step + args.steps,
        "training_data_sha256": training_data_sha256,
        "tokenizer_sha256": tokenizer_sha256,
        "rng_state": capture_rng_state(device),
    }, temporary_checkpoint)
    temporary_checkpoint.replace(checkpoint)
    digest = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    manifest = {
        "format_version": 2,
        "model_name": "MY OWN Coding Model — starter checkpoint",
        "architecture": model.config["architecture"],
        "model_config": model.config,
        "tokenizer": tokenizer.to_dict(),
        "tokenizer_training": {"type": args.tokenizer_type, "requested_merges": args.tokenizer_merges if args.tokenizer_type == "bpe" else 0},
        "training_origin": "random_initialization",
        "training_data": {"path_name": args.data.name, "sha256": training_data_sha256, "examples": len(texts),
                          "source_and_license": args.dataset_source, "provenance": provenance_summary(args.data)},
        "tokenizer_sha256": tokenizer_sha256,
        "validation_data": {"path_name": args.validation_data.name, "sha256": file_sha256(args.validation_data),
                            "provenance": provenance_summary(args.validation_data)},
        "training": {"steps": starting_step + args.steps, "steps_this_run": args.steps, "total_steps": starting_step + args.steps, "resumed_from_step": starting_step, "micro_batch_size": args.batch_size, "gradient_accumulation_steps": args.gradient_accumulation_steps, "effective_batch_size": args.batch_size * args.gradient_accumulation_steps, "learning_rate": args.learning_rate, "seed": args.seed, "device": str(device), "rng_state_saved": True, "rng_state_restored": rng_state_restored},
        "validation": validation,
        "checkpoint": {"file": checkpoint.name, "sha256": digest},
        "created_at": datetime.now(timezone.utc).isoformat(),
        "warning": "Starter checkpoint only. Evaluate on held-out coding tasks before claiming useful coding capability.",
    }
    (args.output / "model-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (args.output / "tokenizer.json").write_text(json.dumps(tokenizer.to_dict(), indent=2) + "\n", encoding="utf-8")
    print(f"Saved checkpoint: {checkpoint}")
    print(f"Manifest: {args.output / 'model-manifest.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
