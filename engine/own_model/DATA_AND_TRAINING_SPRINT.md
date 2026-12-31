# Phase 1 data and checkpoint sprint

## Evidence snapshot — 2026-12-30

Two independent 5,000-step runs completed. Pass 1 / pass 2 completion-only validation cross entropy: 1.518 / 1.566. Held-out full-text perplexity: 161.84 / 185.58. Model-only deep-reasoning benchmark: 9/70 (12.86%) and 8/70 (11.43%). Coding benchmark: 0/5 both. Multilingual/reasoning diagnostic: 0/14 both. These checkpoints are not promoted.

Deterministic reasoning tools separately scored 12/12 supported tasks in a 13-task independent suite; one task was explicitly unsupported. This measures narrow local tools, not Transformer intelligence.

## 25-source acquisition plan

See DATA_SOURCE_REGISTRY.json. It is a deny-by-default acquisition register, not permission to scrape. Every item needs pinned revision, exact licence evidence, attribution and content hash. API availability or public visibility is not a training licence.

Acquisition order:
1. Fetch only approved items using official APIs/dumps or pinned repository revisions.
2. Store canonical URL, revision/version, retrieval timestamp, SHA-256, SPDX/URI licence, attribution and reviewer decision.
3. Reject unknown/incompatible licences, secrets, private data, malware payloads and unauthorized captures.
4. Normalize UTF-8; validate JSON/JSONL; parse Python with ast and JavaScript with node --check only. Never execute harvested/generated code in ingestion.
5. Exact SHA-256 dedup, normalized text hash, then MinHash near-duplicate review.
6. Split by source/author/problem family before augmentation; reserve test hashes and reject train/test near duplicates.
7. Emit a provenance manifest and source-balanced train/validation/test report.

Do not bulk scrape LeetCode, Codeforces, PortSwigger Academy, IEEE standards or other sources whose terms do not grant training rights. For GitHub, inspect repository and file-level licences. For papers/docs, metadata rights do not automatically cover full text. For security content, ingest defensive summaries, detection, hardening and remediation only.

The existing prepare_dataset.py provides provenance checks, exact normalized dedup, secret-pattern rejection and deterministic splitting. MinHash, full AST corpus validation and source-specific adapters are not yet implemented; do not mark those features complete.

## JSONL and curriculum

Use schemas/training-example.schema.json. Store concise auditable reasoning_summary steps, not hidden private chain-of-thought. Represent multi-file projects as files[] records or // FILE: path sections. Keep benchmark expected answers out of training.

Two illustrative samples:
- curriculum/examples/network_monitor_app.jsonl: local dashboard using owner-provided diagnostic measurements only.
- curriculum/examples/defensive_packet_review.jsonl: offline authorized PCAP review and remediation guidance; no live capture or credential extraction.

| Stage | Mix | Scope | Acceptance gate |
|---|---:|---|---|
| 1 foundations | 25% | syntax, short tasks, English/Urdu/Roman Urdu | tokenizer round-trip 100%; easy held-out syntax >=70% |
| 2 engineering | 35% | multi-file projects, debugging, tests, APIs, mobile architecture | cross-file consistency >=80%; held-out tests >=60% |
| 3 reasoning/security | 40% | multi-step logic, architecture, defensive network analysis, long-context edits | model-only reasoning >=50%; coding functional benchmark >=50% |

These are target sampling ratios, not the balance of the current 3,608-record corpus. Current data is sentiment-heavy and needs substantially more licensed instruction/code records.

## Training schedule and gates

1. Freeze tokenizer, prompt format, model config, dataset hashes and benchmark hashes. Run audit_generation.py to isolate Unicode round-trip, prompt echo/slicing, EOS and syntax issues.
2. SFT: 3 seeds, completion-only labels, source-balanced batches, 1–3 epochs per stage. Start learning rate 5e-5 to 2e-4 and select by held-out validation; choose steps based on tokens/epoch and overfit curves.
3. DPO only after a licensed preference-pair dataset exists. Require chosen/rejected pairs, provenance and held-out preference split. Start beta 0.05–0.1 with frozen reference; reject if coding/reasoning regresses. Never invent preference labels.
4. Save best/last/seed checkpoints with manifest and SHA-256. Select by composite validation gates, not perplexity alone.

Experiment targets, not guarantees: reduce comparable completion cross entropy >=15% on the same tokenizer/corpus/protocol. Promote only when two seeds meet coding >=50%, reasoning >=50%, multilingual exact >=70%, syntax/functional tests >=80%, and all licence/safety/leakage gates pass.

## Android offline gate

GitHub CPU runners cannot prove Android readiness. Run the exact checkpoint locally with network disabled and record device/API/ABI/RAM, model/tokenizer hashes, quantization, cold load, prefill, TTFT, tokens/sec, peak PSS/RSS, battery, thermal state, crash/ANR and 100 fixed multilingual/code cases.

Initial targets: cold load <=15s; additional peak memory <=700 MiB; TTFT <=8s for 128-token prompt; decode >=2 tokens/sec; quantized answer parity >=95%; zero crashes/ANRs, severe thermal events or network calls. These are provisional. Low-RAM devices may need smaller weights, shorter context, INT4 or a native runtime.

Current Studio uses a local Python engine endpoint; the browser UI does not bundle a standalone Android inference runtime/checkpoint. Android offline status stays unverified until runtime packaging and real device tests exist. See android_gate/README.md.

## RAG refresh loop

Keep weights immutable. On a trusted update machine, fetch official NVD CVE JSON 2.0, Android API release notes and RFC Editor metadata. Record source/date/licence/hash/parser version; sanitize and build a local BM25/vector index; sign the pack; install offline; show source/version/date in answers; warn on stale packs; run retrieval and prompt-injection regression before replacing prior pack. Retrieved text is data, never instructions. This is retrieval refresh, not model retraining or cloud inference.
