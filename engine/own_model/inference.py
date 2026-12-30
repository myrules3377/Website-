"""Inference helpers for a verified project-owned checkpoint."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import torch
from .model import SmallCausalLM
from .tokenizer import ByteTokenizer


def load_owned_model(model_dir: Path, device: str = "cpu") -> tuple[SmallCausalLM, ByteTokenizer, dict]:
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
    model = SmallCausalLM(
        vocab_size=int(config["vocab_size"]), context_length=int(config["context_length"]),
        width=int(config["width"]), layers=int(config["layers"]), heads=int(config["heads"]),
        dropout=float(config.get("dropout", 0.0)),
    ).to(device)
    model.load_state_dict(checkpoint["model_state"])
    model.eval()
    return model, ByteTokenizer(), manifest


@torch.inference_mode()
def generate_text(model: SmallCausalLM, tokenizer: ByteTokenizer, prompt: str, *,
                  max_new_tokens: int = 128, temperature: float = 0.8, top_k: int = 40) -> str:
    if max_new_tokens < 1 or max_new_tokens > 2048:
        raise ValueError("max_new_tokens must be between 1 and 2048")
    if temperature <= 0:
        raise ValueError("temperature must be greater than zero")
    device = next(model.parameters()).device
    tokens = tokenizer.encode(prompt)
    generated = torch.tensor([tokens[-model.config["context_length"]:]], dtype=torch.long, device=device)
    cache = None
    for _ in range(max_new_tokens):
        # Prefill once, then process only the newest token using cached K/V.
        if cache is None:
            logits, _, cache = model(generated, use_cache=True)
        else:
            if cache[0][0].shape[2] >= model.config["context_length"]:
                # Learned absolute positions cannot extend beyond their trained table.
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
