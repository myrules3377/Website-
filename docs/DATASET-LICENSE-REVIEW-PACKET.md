# Phase 6 external dataset licence review packet

Status: **PENDING HUMAN REVIEW — NOT APPROVED**

This packet is an evidence index for an authorized maintainer/reviewer. It does not provide legal advice and does not itself authorize training. Do not change any registry entry to `approved` until the reviewer has opened the source and licence terms, checked the intended use, and recorded their own identity, timestamp, and notes.

## Sources awaiting review

| Source | Declared licence | Primary source | Licence evidence | Expected data role |
|---|---|---|---|---|
| UCI Roman Urdu Data Set (ID 458), Zareen Sharf (2017), DOI 10.24432/C58325 | CC BY 4.0 | https://archive.ics.uci.edu/dataset/458/roman+urdu+data+set | Same UCI dataset page | Roman Urdu language examples; importer applies a per-label cap |
| UCI Roman Urdu Sentiment Analysis Dataset (RUSAD, ID 854), Mehmood, Essam & Malik (2018), DOI 10.24432/C59046 | CC BY 4.0 | https://archive.ics.uci.edu/dataset/854/roman+urdu+sentiment+analysis+dataset+(rusad) | Same UCI dataset page | Roman Urdu sentiment examples; importer applies a per-label cap |
| Mostly Basic Python Problems (MBPP), Austin et al. (2021), Google Research | CC BY 4.0 (as recorded in repository) | https://huggingface.co/datasets/Muennighoff/mbpp/resolve/d81b8291e5998f5726ab7f35a0a557e761532aac/data/mbpp.jsonl | https://huggingface.co/datasets/google-research-datasets/mbpp | Training split only; task IDs 601–974; validation/test/prompt splits excluded |

## Published source-size evidence (not accepted training counts)

- UCI Roman Urdu Data Set 458: UCI reports 20,000 instances.
- UCI RUSAD 854: UCI reports 11,000 instances.
- MBPP: the repository importer is pinned to the official training task-ID range 601–974 (374 expected IDs); validation, test, and prompt splits are excluded.

These are source-level published sizes, not proof that all rows were downloaded, accepted, unique after normalization, privacy-screened, or eligible for training. Even the two UCI datasets plus the selected MBPP training IDs represent at most 31,374 raw source records before deduplication and filtering. The actual accepted count must come from the dataset preparation report. This source set alone cannot satisfy the 1,000,000-record gate.

## Required human review

For each source, the reviewer must independently verify:

1. The dataset identity, authorship, revision/version, and source snapshot.
2. The exact licence text and whether it covers redistribution, modification, and machine-learning training for this intended use.
3. Attribution requirements and whether attribution is preserved in every exported dataset release.
4. Privacy/PII risks, sensitive content, removal requests, and dataset-specific restrictions.
5. Whether the pinned download/revision actually matches the reviewed source.
6. Whether the proposed subset and transformation comply with the source terms.

Then the authorized reviewer may update only that source's registry entry with:
- `review_status: "approved"`
- `reviewed_by`: their own verifiable name/maintainer identity
- `reviewed_at`: actual ISO-8601 timestamp with timezone
- `review_notes`: concise findings, exact licence version/URL, intended-use decision, and any limitations

Never backdate a review or use another person's identity. If any condition is unclear, leave the source pending or mark it rejected with an explanation.

## Current training gate

All three external entries remain `pending_human_review`. The training workflow must continue to fail closed while any external source is pending or rejected. Project-authored records may be assessed separately under the repository's project-original provenance policy.

## Scale gate

The repository's dataset policy requires at least 1,000,000 unique, accepted records overall, including at least 800,000 train, 100,000 validation, and 100,000 held-out test records. The growth target is 5,000,000. Duplicates, paraphrase copies, oversampling, and repeated templates do not count as new unique records. The pipeline's content hash and cross-split deduplication reports must substantiate the accepted totals. Do not lower these thresholds to make a run green.
