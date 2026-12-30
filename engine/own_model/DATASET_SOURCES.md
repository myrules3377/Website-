# Phase 1 — multilingual and code dataset source register

This file is a research register, not a blanket permission grant. Before any dataset is ingested, retain the official licence text, attribution, source URL, retrieval date, data version and any per-file/per-record licence metadata in a private provenance manifest. The training pipeline's `source` and `license` fields are declarations; they do not independently prove rights.

## Candidate sources

| Source | Published scope | Licence / access notes | Suitable use and limitations |
|---|---|---|---|
| [UCI Roman Urdu Data Set](https://archive.ics.uci.edu/dataset/458/roman+urdu+data+set) | 20,000 Roman Urdu text examples labelled positive, negative or neutral | CC BY 4.0; credit Zareen Sharf and cite DOI 10.24432/C58325 | Useful for Roman Urdu vocabulary and sentiment-domain adaptation. It is not broad instruction, reasoning or general conversation data. |
| [UCI Roman Urdu Sentiment Analysis Dataset (RUSAD)](https://archive.ics.uci.edu/dataset/854/roman+urdu+sentiment+analysis+dataset+(rusad)) | 11,000 Roman Urdu reviews with positive/negative labels | CC BY 4.0; credit Khawar Mehmood, Daryl Essam and Muhammad Kamran Malik; cite DOI 10.24432/C59046 | Useful as a separate labelled sentiment domain. It is not a general language-model corpus; check duplicate overlap with the first UCI corpus before combining. |
| [Maḵẖzan Urdu corpus — original repository](https://github.com/zeerakahmed/makhzan) | About 6.26 million Urdu words | Text directory is standard copyright, with per-item permission metadata. Its README permits analysis/research/development but prohibits raw-text redistribution; review each item's permission and metadata. | Potential private-use source only after reviewing individual permissions and the intended model-training use. Never commit or redistribute the raw text from this source. |
| [Urdu Universal Dependencies UDTB](https://universaldependencies.org/treebanks/ur_udtb/) | Urdu news treebank with linguistic annotations | CC BY-NC-SA 4.0 | Exclude from any commercial-capable release unless the project explicitly accepts the non-commercial and share-alike terms after review. It is a narrow news/treebank dataset, not general Urdu prose. |
| [GitHub Multilingual Repositories Dataset](https://blog.github.com/ai-and-ml/llms/accelerating-researchers-and-developers-building-multilingual-ai-with-a-new-open-dataset/) | Repository-level metadata that identifies repositories with non-English developer content | CC0-1.0 according to GitHub's publication | Useful for dataset discovery and coverage analysis only. It is metadata, not the underlying README/issue/PR text or source code. |
| [The Stack v2](https://huggingface.co/datasets/bigcode/the-stack-v2-train-full-ids) | Large multi-language source-code corpus | Bulk access is gated and requires an agreement with Software Heritage/INRIA; each code item has provenance/licence constraints. | Do not bulk-download or train from it without the required agreement and a licence-filtering process. Its size is not suitable for a phone-first workflow. |

## Required ingestion policy

1. Prefer CC0, CC BY 4.0, or clearly compatible permissive code licences, while preserving all required attribution and notices. Have a responsible adult review licence obligations before redistributing a trained model or product.
2. Never infer a licence from a dataset title, host platform or a source's general reputation. Verify the exact dataset version and its official licence.
3. Preserve per-file/per-record licence metadata when upstream rights vary. Exclude records with unknown, incompatible, non-commercial or unclear permissions from the production corpus.
4. Deduplicate across sources and across train/validation/test splits. Keep held-out test questions private and never train on them.
5. Audit language and domain balance. Roman Urdu sentiment datasets alone do not provide general Roman Urdu reasoning; an Urdu treebank does not represent general Urdu conversation; source code alone does not teach natural-language intent.
6. Do not publish raw corpora whose terms prohibit redistribution. Store restricted source material privately and only where the permission allows the intended use.
7. Record the source URL, retrieval date, version, checksum, official licence, required attribution and transformation history for every ingested dataset.

## Current project state

No third-party corpus is bundled or claimed as ingested by this register. The repository currently contains 408 project-authored curriculum records (200 coding problem-solving lessons plus 25 defensive cybersecurity lessons and the other existing foundation records). A previous CPU training experiment used 321 training examples, 38 validation examples and 49 held-out test examples. This is a small prototype dataset, not a sufficiently large or balanced multilingual foundation corpus.

The UCI Roman Urdu datasets are a realistic, small, CC BY 4.0 data-ingestion starting point, but the project still needs original/licensed Urdu-script instruction and reasoning text, Roman Urdu instruction and reasoning text, and a carefully licence-filtered code corpus. The project must pass its configured minimum-size and per-language quality gate before any production-scale training claim.
