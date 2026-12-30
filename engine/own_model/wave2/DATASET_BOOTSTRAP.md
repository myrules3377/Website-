# 100k MIT CodeSearchNet bootstrap collection

This is a reproducible bootstrap collection job for the MY OWN VIP AI CODE STUDIO
Wave 2 dataset pipeline.

## Stored candidate artifact

A verified 120,000-record candidate collection is retained as the GitHub Actions
artifact `codesearchnet-mit-bootstrap-120k`. Its registry, workflow run, and
archive checksum are recorded in [data/wave2/bootstrap/README.md](../../../data/wave2/bootstrap/README.md).
The Wave 2 CI downloads and audits the artifact automatically. The raw JSONL
files are not checked into Git because the unpacked train split is larger than
GitHub's 100 MB single-file limit.
