# Phase 1 — Original checkpoint and architecture audit

**Audit date:** 2026-12-30  
**Source:** GitHub Actions run #59, artifact `multilingual-curriculum-training-experiment`  
**Run:** https://github.com/myrules3377/Website-/actions/runs/52709114657

## Result

The original project-owned model checkpoints are present in the Run #59 artifact. Both checkpoint bundles passed the safe integrity/metadata audit. The earlier message that no original checkpoint was ready was too broad: the checkpoint files exist and are structurally valid, but the browser-only Studio currently has no installed inference runtime or model loader.

The first local audit used PyTorch `torch.load(..., weights_only=True)` and passed 14 integrity/metadata checks for each real checkpoint. GitHub Actions Run #553 downloaded the original Run #59 artifact (and verified its ZIP digest), audited both real checkpoint directories, reconstructed the exact `SmallCausalLM` architecture, and loaded both state dictionaries with `strict=True`. Both real checkpoint audits passed with zero errors. The same workflow ran the positive and corrupted-checkpoint tests (2 passed), and both frontend verification passes succeeded.

| Check | Pass 1 | Pass 2 |
|---|---:|---:|
| Safe PyTorch checkpoint load | PASS | PASS |
| Checkpoint SHA-256 matches manifest | PASS | PASS |
| Tokenizer fingerprint matches manifest and checkpoint | PASS | PASS |
| Tokenizer vocabulary matches model config | PASS | PASS |
| Checkpoint config matches manifest | PASS | PASS |
| Training-data fingerprint matches | PASS | PASS |
| Model state present; all entries tensors | PASS | PASS |
| All floating-point weights finite | PASS | PASS |
| Architecture dimensions and embedding shape | PASS | PASS |
| Training step recorded | 6,000 | 6,000 |\n| Exact `SmallCausalLM` reconstruction + strict state load | PASS | PASS |
| Audit errors | 0 | 0 |

## Verified model configuration

- Architecture: `small-causal-transformer-v3-rope-gqa-rmsnorm-swiglu`
- Vocabulary: 759 tokens
- Context length: 128 tokens
- Width: 64
- Transformer layers: 2
- Query heads: 4
- Key/value heads: 2
- Parameters: 141,056
- Tokenizer: `byte-bpe-v1`
- Training origin: random initialization (project-owned model; not pretrained third-party weights)
- Checkpoint size: 1,722,890 bytes per pass
- Pass 1 checkpoint SHA-256: `d8c0fd00a839b5e0b5e1e4dd5586960b7ee457f2b0d82adc39255ec10d9aacb1`
- Pass 2 checkpoint SHA-256: `1dc0a11ba3ef2d0673f522d827e97a9b3d256747e057a1042e51a5fbd42eacda`
- Shared tokenizer SHA-256: `80cfc45def261b5494d078d4d3c173d23471a8637c584ccbd971b421fa1d5e75`

Both passes use the same model configuration, training dataset fingerprint and tokenizer fingerprint. They are separate training runs with different random seeds; Pass 2 is not a continuation/resume of Pass 1.

## Quality is a separate question

Run #59 recorded:
- Coding benchmark: 0/5 (0%) on both passes; generated code was not executed.
- Deep reasoning: Pass 1 5/70 (7.14%); Pass 2 7/70 (10%).
- Multilingual reasoning: Pass 1 0/14 (0%); Pass 2 1/14 (7.14%).
- Held-out perplexity: Pass 1 184.049; Pass 2 189.642 (Pass 2 is worse on this metric).

The benchmark sizes are small. These results are diagnostics, not a complete measure of intelligence or coding ability.

## Final Phase 1 verification\n\n- GitHub Actions Run #553: https://github.com/myrules3377/Website-/actions/runs/52733985713\n- Original Run #59 artifact downloaded and ZIP digest verified.\n- Pass 1 actual checkpoint audit: PASS, 16 checks true, zero errors.\n- Pass 2 actual checkpoint audit: PASS, 16 checks true, zero errors.\n- Checkpoint audit unit tests: 2 passed.\n- Frontend verification pass 1 and pass 2: PASS (typecheck, tests, build).\n\n## Checkpoint availability and integration state

The audited weights are in the Run #59 Actions artifact, not committed as binary files in this repository. Artifact ID: `18223851291`; it expires 2027-01-29. Keep a local backup before expiry.

The `remove-local-http-engine` branch intentionally removes the FastAPI server and frontend HTTP client. Therefore:
- The checkpoint is integrity-valid.
- It is **not currently loaded by the GitHub Pages website**.
- No browser-side inference adapter has been implemented or verified.
- This phase does not claim inference, prompt-to-app generation, or phone performance.

## Reproduce the audit

From the repository's `engine` directory, with the training requirements installed:

```bash
python -m own_model.audit_checkpoint --model-dir /path/to/pass-2
```

The command emits a JSON report and exits non-zero if any required integrity or architecture check fails.

**Phase 1 status: COMPLETE — checkpoint integrity, tokenizer/config consistency, exact architecture reconstruction, and strict state-dictionary loading passed for both original Run #59 checkpoints in GitHub Actions Run #553.** The checkpoint audit tests passed (2/2), and frontend typecheck/tests/build passed in both verification passes. This confirms checkpoint integrity and load compatibility only; it does not certify coding quality, inference speed, or website integration. Those are later phases.
