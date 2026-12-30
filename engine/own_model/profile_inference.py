"""Measure local offline inference latency and peak process memory."""
from __future__ import annotations
import argparse
import json
try:
    import resource
except ImportError:  # pragma: no cover - Windows
    resource = None
import statistics
import sys
import time
from pathlib import Path
import torch
from .inference import generate_text, load_owned_model


def profile(model_dir: Path, *, prompt: str, new_tokens: int = 64,
            iterations: int = 3, device: str = "cpu", quantize_cpu: bool = False) -> dict:
    if iterations < 1 or new_tokens < 1:
        raise ValueError("iterations and new_tokens must be positive")
    model, tokenizer, manifest = load_owned_model(model_dir, device=device, quantize=quantize_cpu)
    durations = []
    output_chars = 0
    generated_tokens = 0
    for _ in range(iterations):
        started = time.perf_counter()
        output = generate_text(model, tokenizer, prompt, max_new_tokens=new_tokens, temperature=1.0, top_k=1, do_sample=False)
        if device.startswith("cuda"):
            torch.cuda.synchronize()
        durations.append(time.perf_counter() - started)
        output_chars = len(output)
        generated_tokens = max(0, tokenizer.count_tokens(output) - tokenizer.count_tokens(prompt))
    if resource is None:
        peak_rss_mib = None
    else:
        peak_rss_raw = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        peak_rss_mib = peak_rss_raw / (1024 * 1024) if sys.platform == "darwin" else peak_rss_raw / 1024
    return {
        "model_name": manifest.get("model_name"),
        "checkpoint_sha256": manifest.get("checkpoint", {}).get("sha256"),
        "device": device,
        "decoding_mode": "greedy",
        "quantized_int8": quantize_cpu,
        "context_limit_tokens": model.config["context_length"],
        "position_encoding": model.config.get("position_encoding"),
        "parameter_count": None if quantize_cpu else model.parameter_count(),
        "prompt_tokens": tokenizer.count_tokens(prompt),
        "requested_new_tokens": new_tokens,
        "iterations": iterations,
        "latency_seconds": durations,
        "mean_latency_seconds": statistics.mean(durations),
        "generated_tokens_last_run": generated_tokens,
        "tokens_per_second_estimate": generated_tokens / durations[-1] if durations[-1] else 0.0,
        "peak_process_memory_mib": peak_rss_mib,
        "output_characters_last_run": output_chars,
        "measurement_note": "Machine-specific diagnostic. Run on the target Android device to measure its actual latency and RAM; this report is not a mobile-device claim.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Profile local offline model inference latency and memory.")
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--prompt", default="Explain a Python function in simple English.")
    parser.add_argument("--new-tokens", type=int, default=64)
    parser.add_argument("--iterations", type=int, default=3)
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    parser.add_argument("--quantize-cpu", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.quantize_cpu and args.device != "cpu":
        parser.error("--quantize-cpu requires --device=cpu")
    report = profile(args.model_dir, prompt=args.prompt, new_tokens=args.new_tokens,
                     iterations=args.iterations, device=args.device, quantize_cpu=args.quantize_cpu)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
