# Held-out model evaluation

Use `python -m own_model.evaluate` after preparing a separate validation or test JSONL file. The evaluator loads only a manifest-declared, SHA-256-verified project-owned checkpoint and computes token-weighted cross-entropy and perplexity without executing any dataset content.

```bash
PYTHONPATH=engine python -m own_model.evaluate \
  --model-dir engine/models/own-model \
  --data engine/data/prepared/test.jsonl \
  --device cpu \
  --output engine/reports/heldout-evaluation.json
```

Keep the held-out file out of training. Perplexity is only a diagnostic language-modelling metric; it does not prove that the model can build applications. Acceptance also requires representative multi-file coding tasks, syntax/build checks, hidden tests, multilingual prompt tests, and human review. Tiny synthetic smoke data is only for checking the training/evaluation software path.
