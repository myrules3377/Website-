# Phase 6 CC0 coding dataset candidate review

Status: PENDING — candidate only; not approved for training or downloaded.

## Candidate

- Name: KoalaAI/GitHub-CC0
- Dataset page: https://huggingface.co/datasets/KoalaAI/GitHub-CC0
- Dataset card: https://huggingface.co/datasets/KoalaAI/GitHub-CC0/blob/main/README.md
- Licence metadata displayed by the Hub: `cc0-1.0`
- Dataset card description: source code and metadata from 9,000 GitHub repositories; the card says the included repositories were selected as CC0 or Unlicense and describes uses including code generation, code search, summarization, and analysis.
- Hosted dataset size displayed by the Hub: 2.53 GB.
- Snapshot observed: main page showed commit `e7b322c` (full revision `e7b322c848d90759cc0c5db57dc2e0497357ed41`).

## Why it is a promising candidate

The Hub exposes CC0-1.0 metadata and the dataset card explicitly describes the source repositories as CC0 or Unlicense. The card lists multiple programming languages, including Python, JavaScript, Java, C#, C++, Ruby, PHP, Go, Swift, and Rust. This could contribute code examples for generation, search, and analysis.

## Required checks before any download/import/training

1. Pin the exact immutable dataset revision and record the file manifest and SHA-256 hashes.
2. Inspect the actual JSONL schema and a statistically useful sample before writing an importer.
3. Verify that each record maps to a source repository and that the repository's actual licence is CC0-1.0 or Unlicense; do not rely only on the aggregate dataset card.
4. Preserve per-repository source URL, repository revision, licence identifier, and attribution/provenance metadata.
5. Reject records with missing/ambiguous licence metadata, vendored third-party code, generated/binary/minified files, secrets, credentials, personal data, or unsafe content.
6. Deduplicate exact and near-duplicate code, detect train/validation/test leakage, and report language and repository coverage.
7. Confirm the dataset's current terms and the intended private offline model-training use. The repository's existing policy requires a human reviewer to record approval; do not fabricate reviewer identity, date, or notes.
8. Estimate download, decompression, preprocessing, storage, RAM, and training costs before attempting a full 2.53 GB download. Prefer a bounded audit sample first.

## Training gate

This candidate is **not admitted** to the training corpus yet. Do not add its records to the approved-source registry, do not set `license_review_status=approved`, and do not start training from it until all checks above pass and the required review metadata is genuinely recorded.

## Model-quality note

This is primarily a source-code corpus, not an instruction-following or reasoning dataset. It may improve code-language exposure, but it does not by itself teach reliable debugging, multi-file planning, long-context reasoning, or natural-language instruction following. Keep those capabilities in separately sourced, validated instruction and evaluation datasets. Never claim model capability from record counts alone.
