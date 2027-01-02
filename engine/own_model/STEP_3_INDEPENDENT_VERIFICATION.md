# Step 3 — Independent Answer Verification and All-Skill Audit

Overall status: IN PROGRESS. The 13-record reasoning benchmark passes. The new tracked-corpus inventory is committed and awaiting CI. All-skill answer verification and the human/legal/privacy/split gates remain incomplete.

## Independent reasoning benchmark — PASS

All 13 prompts in `benchmarks/independent_reasoning.jsonl` have answer packets and pass deterministic independent proof oracles in `benchmarks/independent_reasoning_answer_packets.jsonl`.

| Verification | Records | Result |
|---|---:|---|
| English / Roman Urdu / Urdu arithmetic | 5 | PASS |
| Transitive relation chains | 4 | PASS |
| Strict ordering | 1 | PASS |
| Restricted Python integer tracing | 1 | PASS |
| Modus ponens / modus tollens | 2 | PASS |
| **Total** | **13/13** | **PASS** |

The verifier uses bounded integer arithmetic, explicit relation-chain validation, strict order checks, restricted integer-operation tracing, and structured conditional inference. It does not execute arbitrary Python or trust a rubric as proof. Regression tests reject corrupted relation, ordering, trace, and conditional records.

## All tracked curricula — inventory implementation added

New implementation: `engine/own_model/corpus_inventory.py`.

New regression test: `engine/tests/test_corpus_inventory.py`.

The inventory scans every tracked JSONL file under `engine/own_model/curriculum` and `engine/own_model/benchmarks`, validates JSON object rows, records file/category counts, computes duplicate prompt/source-text counts, and independently re-runs the answer-packet verifier.

Crucial classification rules:
- A prompt or source text is not a gold answer.
- `expected_answer_criteria` and `quality_criteria` are rubrics, not verified answer targets.
- `expected_contains` fixtures are weak output checks, not complete gold answers.
- Only answer packets with explicit answer, explanation, and supported verification evidence are counted as independently verified.
- The inventory always sets `training_eligible=false`; it cannot approve training.

The regression test checks the repository's real tracked corpora, expects all 13 reasoning packets to remain VERIFIED, and asserts that all-skill coverage and training eligibility stay pending/blocked rather than being falsely promoted.

## Remaining all-skill work — NOT COMPLETE

The registry contains 28 named skills plus debugging, reasoning, defensive cybersecurity, and multilingual curriculum families. Existing generators produce many scenario prompts and quality criteria, but these are not equivalent to independently verified answer targets. The tracked multilingual foundations corpus is explanatory source material; cybersecurity and ethical cybersecurity corpora are scenario prompts; the debugging generator emits repair criteria; empathy/listening generators emit rubrics. They require actual answer targets and appropriate independent review before training use.

1. Run the new full corpus inventory in CI and reconcile every file/category/source membership.
2. Map every registered skill to canonical corpus records and materialize missing skill corpora without duplicating records or treating criteria as answers.
3. Add answer targets and worked explanations for objective tasks, then independent deterministic oracles where correctness can be computed safely.
4. Keep open-ended software design, debugging, conversation, and defensive-security answers REVIEW_REQUIRED until a qualified human review records scope, reviewer, date, rubric version, decision, and evidence.
5. Implement isolated, resource-limited execution for generated code answers before claiming executable-test verification. Do not execute arbitrary curriculum code in the general validator.
6. Complete provenance/licence review using official terms and per-record/source attribution; project metadata declarations alone are not legal verification.
7. Complete privacy/secret/PII checks and train/validation/test leakage checks across all shards.
8. Re-run CI twice after all changes and inspect every job and test result.

## Current gates

| Gate | Status |
|---|---|
| Registry scope | PASS |
| 13-record reasoning benchmark | PASS |
| Tracked-corpus inventory implementation | COMMITTED — CI PENDING |
| All-skill answer coverage | PENDING |
| Open-ended answer human review | PENDING |
| Independent legal/licence review | PENDING |
| Privacy and secret scan | PENDING |
| Train/validation/test leakage audit | PENDING |
| Comprehensive training eligibility | BLOCKED |

## Training gate and architecture

Training remains BLOCKED until all-skill coverage and every required review, provenance, privacy, split, and workflow gate passes. No training was started. The Studio's offline-first architecture is unchanged; no hosted AI calls or external training datasets were introduced.
