# Phase 6 — Dataset Eligibility Gate

This gate is a data-quality and provenance check only. It does not train a model,
promote a checkpoint, or provide legal certification.

## Run

Install the same streaming reader used by the audit workflow. The CLI requires
 both the saved licence directory and the pinned shard checksum manifest:

```bash
python -m pip install zstandard
python engine/own_model/dataset_eligibility.py \
  --records /path/to/directory-containing-pinned-jsonl-zst-shards \
  --licence-index /path/to/repository-licence-index.jsonl \
  --licence-dir /path/to/saved-license-files \
  --shard-checksums /path/to/shards.sha256 \
  --output /path/to/eligibility-output
```

The records directory must contain the complete pinned `*.jsonl.zst` shard set.
The checksum manifest must match the audit report's SHA-256 and every shard byte
must match its manifest entry. The audit report must describe that exact corpus
revision and include the expected shard count, processed shard count, valid record count, unique repository count,
malformed record count, and licence collection completeness flag.

## Six fail-closed gates

1. **Audit completeness:** every expected shard processed, no malformed records,
   and one repository licence-index entry for every unique repository.
2. **Licence and human review:** every repository must have a saved licence file,
   an SPDX identifier in the explicit allowlist (`CC0-1.0`, `Unlicense`), and
   source-specific human review metadata (`review_status=approved`,
   `reviewed_by`, timezone-aware `reviewed_at`, and `review_notes`).
3. **Privacy:** scan record text and metadata for credential, email, and phone
   patterns. Flagged records are excluded; incomplete scans fail.
4. **Deduplication:** remove exact normalized duplicates and near duplicates
   using 64-bit SimHash locality-sensitive buckets. Repository language metadata
   is not treated as proof that every file in that repository is code; language
   classification uses record text, file extension, and MIME hints.
5. **Splits:** assign unique eligible records deterministically to disjoint
   repository-grouped 80/10/10 train/validation/test splits so records from the
   same repository cannot leak across train, validation, and held-out test.
6. **Scale and coverage:** require at least 1,000,000 unique eligible records
   and at least 100 records in each of English/other, Urdu-script, Roman Urdu,
   and programming-code language families.

## Output and safety

- `eligibility-report.json` is always written when the input scan completes.
- Train/validation/test JSONL files are published only if all six gates pass.
- Existing split files are removed before each run so a blocked run cannot leave
  stale training data behind.
- The report always sets `training_started=false` and `training_eligible=false`.
  A passing report means only that the automated gates passed; separate human
  approval is still required before any training.
- Do not add reviewer names, dates, or approval notes unless the real reviewer
  supplied those details. Do not infer permission from a dataset title or host.
