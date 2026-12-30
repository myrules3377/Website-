# Wave 2 executable components

- ingest.py imports already-downloaded JSONL only; exact source quotas and allowlisted licence strings are required. It does not crawl or grant rights.
- contamination.py applies exact/contiguous n-gram checks plus a deterministic MinHash-style similarity estimate. Run against every held-out eval split before training.
- curriculum.py builds deterministic 25/35/40 stage mixes and adds a bounded replay fraction.
- sandbox_eval.py refuses unsandboxed execution. Docker is required; no network, read-only source mount, dropped capabilities, memory/CPU/PID limits.
- coding_root_cause.py checks tokenizer round-trip and prompt/EOS harness basics, then optional sandbox smoke.
- dpo_train.py is a real reference-policy DPO optimization step; it requires preference pairs whose chosen attempt passed tests and rejected attempt failed tests, plus provenance.
- rag_update.py builds a hash-pinned local knowledge pack from already approved JSONL. It does not fetch remote content or execute retrieved instructions.
- android_benchmark.py collects Android cold-launch, memory and thermal snapshots. It does not pretend launch timing is model inference throughput.

Important integration boundary: this first Wave 2 PR adds the executable curriculum mixer and training components, but does not silently change the existing main training objective or promote checkpoints. DPO's exported policy state requires a reviewed checkpoint packaging step before it can be loaded as a production manifest. The 100k target is a hard measured gate, not fabricated data volume.
