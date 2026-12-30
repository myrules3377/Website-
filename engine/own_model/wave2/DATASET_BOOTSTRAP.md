# 100k MIT CodeSearchNet bootstrap collection

This is a reproducible bootstrap collection job for the MY OWN VIP AI CODE STUDIO
Wave 2 dataset pipeline.

## Upstream source

- Dataset: https://huggingface.co/datasets/PiotrSty/code-search-net-mit
- Pinned revision: `e7b0533`
- Dataset card: MIT-only CodeSearchNet union; reports 311,005 records and per-repository
  GitHub licence API checks.
- Upstream attribution and notices must be preserved.

The upstream card explicitly lists residual risks: licence-file detection can be
imperfect, vendored/generated files may carry other licences, and PII screening
was not performed upstream. This collector applies basic automated email/secret
screening but does not establish legal approval or complete privacy clearance.

## Output targets

- `train.jsonl`: 100,000 records
- `validation.jsonl`: 10,000 records
- `test.jsonl`: 10,000 records

Collection uses the upstream train table's original `split` field. It does not
relabel validation/test examples as training data. Each record keeps repository,
permalink, commit revision, licence evidence URL, language, upstream record ID,
and SHA-256.

## Important gate

The output is a **candidate bootstrap corpus**. Every record is explicitly marked
`pending_manual_review`; it is not eligible for the strict production training
gate until rights and privacy review is recorded. Do not change the review status
automatically to `approved`. This single-source bootstrap does not satisfy the
separate 25-source / 4,000-per-source Wave 2 quota.

## Run locally

```bash
python -m pip install "datasets==3.3.2" "pyarrow==19.0.1"
PYTHONPATH=engine python -m own_model.wave2.collect_codesearchnet --output data/wave2/bootstrap
```
