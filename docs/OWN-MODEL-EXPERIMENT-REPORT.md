# Experiment report — first own-model CPU smoke run

**Workflow:** [Own Model CPU Smoke Experiment](https://github.com/myrules3377/Website-/actions/runs/52562309982)  
**Source commit:** `d8bd247df65531acdfc77f0590327f2f205cf2e1)  
**Result:** PASS for pipeline integration only.

## Configuration

- Architecture: `small-causal-transformer-v1`
- Initialization: random weights; no pretrained checkpoint
- Device: GitHub Actions hosted CPU runner
- Training corpus: 80 repeated rows derived from 10 short synthetic strings authored in the workflow
- Languages represented in examples: Roman Urdu, English, Urdu script, Python, JavaScript, Kotlin, SQL, HTML, C++, Dart
- Training: 12 steps, batch size 2, context 64, width 32, 1 layer, 2 attention heads, seed 42
- Optimizer: AdamW, learning rate 0.001

## Observed training loss

| Step | Training loss |
|---:|---:|
| 1 | 5.5569 |
| 2 | 5.5356 |
| 3 | 5.5180 |
| 4 | 5.4897 |
| 5 | 5.4060 |
| 6 | 5.3930 |
| 7 | 5.3535 |
| 8 | 5.3140 |
| 9 | 5.2046 |
| 10 | 5.1966 |
| 11 | 5.1888 |
| 12 | 5.1071 |

Training loss decreased during this short run. **No held-out validation score was measured**, so this does not establish generalization or coding quality.

## Verified outputs

- Training command completed successfully.
- A checkpoint, tokenizer metadata and model manifest were saved.
- The manifest identifies random initialization and the checkpoint SHA-256.
- The inference loader verified the checkpoint hash and loaded the model.
- Bounded autoregressive generation ran and preserved the supplied prompt prefix.
- The workflow uploaded the `own-model-cpu-smoke-experiment` artifact (88,631 bytes; artifact ID `18162985573`).

[Download the experiment artifact from GitHub Actions](https://github.com/myrules3377/Website-/actions/runs/52562309982)

## Interpretation and limits

This is a repeatable training/save/load/inference smoke experiment, not a useful coding model. The dataset is deliberately tiny and synthetic; the network is deliberately tiny; the run is only 12 optimizer steps. It is not an instruction-tuned assistant, does not demonstrate multi-file project generation, and is not suitable for deployment as the Studio's coding brain.

A meaningful model experiment still requires a documented licensed dataset, train/validation/test separation, a longer resource-measured run, held-out coding benchmarks, and quality thresholds. The model API added to the engine only exposes bounded low-level text generation from a separately installed verified checkpoint.


## Repeated verification run

A second GitHub Actions run repeated the same scratch-training and checkpoint-inference experiment twice, each from the same fixed seed and configuration:

- [Two-pass experiment workflow](https://github.com/myrules3377/Website-/actions/runs/52563465157) — overall success.
- Pass 1: training and checkpoint inference succeeded.
- Pass 2: training and checkpoint inference succeeded.
- Both passes reported the same training-loss endpoints: 5.5569 at step 1 and 5.1071 at step 12.
- The workflow uploaded a combined two-pass artifact (177,553 bytes; artifact ID `18161744527`).

The full frontend/backend CI was also configured to run two verification passes. [Two-pass CI run](https://github.com/myrules3377/Website-/actions/runs/52563465207) completed successfully. The latest website build and deploy [completed successfully](https://github.com/myrules3377/Website-/actions/runs/52563465201), and the [GitHub Pages preview workflow](https://github.com/myrules3377/Website-/actions/runs/52563465108) completed successfully.

These are repeated pipeline checks, not a held-out model quality benchmark. The coding-model completion gates remain open.
