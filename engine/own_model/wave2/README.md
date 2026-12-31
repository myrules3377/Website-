# Wave 2 executable components

- `ingest.py` imports already-downloaded JSONL only; exact source quotas and allowlisted licence strings are required. It does not crawl or grant rights.
- `corpus_gate.py` verifies actual train/validation/test files, 100k unique train rows, all configured source quotas, SHA-256 integrity, HTTPS provenance, recorded human rights-review metadata, secret/PII review flags, and exact split overlap.
- `contamination.py` applies exact/contiguous n-gram checks plus deterministic MinHash-style similarity. Run against every held-out eval split before training.
- `curriculum.py` builds deterministic 25/35/40 stage mixes and adds a bounded replay fraction.
- `sandbox_eval.py` requires Docker isolation: no network, read-only source mount, dropped capabilities, and resource limits.
- `coding_root_cause.py` checks tokenizer round-trip and prompt/EOS harness basics.
- `dpo_train.py` requires preference pairs where chosen passed tests and rejected failed tests, plus provenance.
- `rag_update.py` builds a hash-pinned local knowledge pack from already approved JSONL.
- `android_benchmark.py` collects Android launch, memory and thermal snapshots; it is not model inference throughput.

## Real 100k corpus acceptance

Prepare `data/wave2/{train,validation,test}.jsonl`, then run:

```bash
PYTHONPATH=engine python -m own_model.wave2.corpus_gate \
  --data-dir data/wave2 \
  --quotas engine/own_model/wave2/source_quotas.json \
  --minimum 100000 \
  --report artifacts/corpus-gate.json
```

Every record must contain source ID, immutable revision, source URL, exact licence, attribution, text, SHA-256, HTTPS rights-evidence URL, recorded human rights approval, and secret/PII review flags. The gate checks declarations and integrity; it does not independently decide copyright or grant permission. A qualified human must review actual terms and intended training use.

The 100k target is a measured gate, not fabricated data volume. This workflow does not automatically crawl all 25 sources. It stays red until the real corpus exists and passes.
