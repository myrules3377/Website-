# Wave 2 candidate corpus registry

**Status:** collected candidate artifact; human rights/privacy review pending.  
**Split target:** 100,000 train + 10,000 validation + 10,000 test = 120,000 records.  
**Source:** PiotrSty/code-search-net-mit, pinned revision `e7b0533`.  
**Artifact:** `codesearchnet-mit-bootstrap-120k`  
**Latest artifact ID:** `18221063101`  
**Latest successful collection run:** https://github.com/myrules3377/Website-/actions/runs/52703396834  
**Latest artifact SHA-256:** `c1353de5654294725cd3a2a86683a144fab1a75abf04ccb02019c13cf80cf8b3`

## How the project consumes it

The Wave 2 workflow downloads the named Actions artifact into
`data/wave2/bootstrap/`, validates all three split counts, checks per-split
uniqueness and cross-split hash separation, then runs evaluation contamination
checks. The dataset is retained as a workflow artifact rather than committed as
a 201 MB unpacked JSONL tree (the train split alone exceeds GitHub's 100 MB
single-file repository limit).

## Mandatory restrictions

- All records remain `pending_manual_review`.
- No training, checkpoint promotion, or production approval is allowed until
  rights, attribution, privacy/PII, and source restrictions are reviewed.
- This is one source only; it does not satisfy the separate 25-source quota.
- The artifact expires according to GitHub Actions retention; rerun the
  collection workflow to regenerate it when needed.
