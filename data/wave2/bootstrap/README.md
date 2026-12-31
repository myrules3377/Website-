# Wave 2 candidate corpus registry

**Status:** collected candidate artifact; human rights/privacy review pending.  
**Split target:** 100,000 train + 10,000 validation + 10,000 test = 120,000 records.  
**Source:** PiotrSty/code-search-net-mit, pinned revision `e7b0533`.  
**Artifact:** `codesearchnet-mit-bootstrap-120k`  
**Latest artifact ID:** `18221003770`  
**Latest successful collection run:** https://github.com/myrules3377/Website-/actions/runs/52703758295  
**Latest artifact SHA-256:** `6b876e81825c5055568f196327442ec165b7430421983b28ddde444f3fb01bf0`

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


## Latest audit findings (2026-12-30)

The latest run passed split counts, per-split unique content hashes, and exact cross-split hash separation. Its contamination-check step completed the scan function but failed while writing the report because the `artifacts/` directory had not been created. The workflow was patched to create that directory before the scan; a fresh successful run is still required to verify the fix.

A separate offline scan of the downloaded artifact found 120,000 records from one source only. All 120,000 remain `pending_manual_review`, and all 120,000 have `pii_reviewed: false`. A heuristic scan flagged phone-like strings and IPv4-like strings for review; these may include code examples and are not confirmed personal data. The corpus is not approved for training, and it does not satisfy the 25-source requirement.
