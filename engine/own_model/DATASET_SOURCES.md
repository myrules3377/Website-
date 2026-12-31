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
| [Mostly Basic Python Problems (MBPP)](https://github.com/google-research/google-research/tree/master/mbpp) | 974 crowd-sourced Python programming tasks with reference solutions and automated examples | CC BY 4.0 as stated by the [Hugging Face dataset card](https://huggingface.co/datasets/google-research-datasets/mbpp); attribute Austin et al., *Program Synthesis with Large Language Models* (2021), and Google Research | Import only the official training IDs 601–974. Keep IDs 511–600 (validation), 11–510 (test), and 1–10 (prompting) out of training. The project importer pins the dataset mirror revision and records SHA-256 provenance. |
| [The Stack v2](https://huggingface.co/datasets/bigcode/the-stack-v2-train-full-ids) | Large multi-language source-code corpus | Bulk access is gated and requires an agreement with Software Heritage/INRIA; each code item has provenance/licence constraints. | Do not bulk-download or train from it without the required agreement and a licence-filtering process. Its size is not suitable for a phone-first workflow. |

## Required ingestion policy

1. Prefer CC0, CC BY 4.0, or clearly compatible permissive code licences, while preserving all required attribution and notices. Have a responsible adult review licence obligations before redistributing a trained model or product.
2. Never infer a licence from a dataset title, host platform or a source's general reputation. Verify the exact dataset version and its official licence.
3. Preserve per-file/per-record licence metadata when upstream rights vary. Exclude records with unknown, incompatible, non-commercial or unclear permissions from the production corpus.
4. Deduplicate across sources and across train/validation/test splits. Keep held-out test questions private and never train on them.
5. Audit language and domain balance. Roman Urdu sentiment datasets alone do not provide general Roman Urdu reasoning; an Urdu treebank does not represent general Urdu conversation; source code alone does not teach natural-language intent.
6. Do not publish raw corpora whose terms prohibit redistribution. Store restricted source material privately and only where the permission allows the intended use.
7. Record the source URL, retrieval date, version, checksum, official licence, required attribution and transformation history for every ingested dataset.

## Current project state (2026-12-30)

No third-party raw dataset files are committed to the repository. The curriculum-training GitHub Actions workflow downloads the two official UCI archives to a temporary runner directory, retains per-record source/licence attribution in the generated corpus, and uploads only experiment reports/checkpoints as a temporary workflow artifact.

The latest completed import selected 500 examples per sentiment label from each source (where available), cross-source deduplicated the two imports, and dropped conflicting labels. It retained 2,500 unique Roman Urdu reviews: 1,000 negative, 500 neutral and 1,000 positive. The two source datasets contributed 1,500 and 1,000 records respectively; no cross-source duplicates or conflicting-label rows were found in this selected sample.

The base prepared corpus contained 2,908 accepted records, split into 2,314 train, 283 validation and 311 test. The workflow then added 700 project-authored reasoning examples (100 each across seven categories). The final training corpus contained 3,608 records: 2,874 train, 353 validation and 381 test. Reported language coverage was 2,600 Roman Urdu, 102 Urdu-script and 203 programming-code records.

**Important balance limitation:** most Roman Urdu records are sentiment-labelled reviews, not general instruction-following or reasoning data. Urdu-script and code coverage are still small. The corpus remains below the 10,000-record production-candidate gate and does not constitute a broad, high-quality foundation-model dataset.

A completed 2,000-step baseline experiment produced only 4/70 and 3/70 exact model answers across two independent training seeds; its separate five-task coding benchmark scored 0/5. Validation completion cross-entropy was 2.04 and 1.85 respectively, while full-text held-out perplexity was approximately 169 and 176. The deterministic reasoning tools scored 70/70 on their generated held-out task families, but that is a narrow algorithmic result—not Transformer intelligence. A separate manually authored 12-task generalization check measured 9/12 tool coverage, with 9/9 exact answers among supported tasks and 3 unsupported paraphrase/word-problem tasks.

The current 5,000-step-per-run training experiment is a further attempt to improve the original model; its outcome must be evaluated before any capability claim. Even a better score on this small corpus will not replace larger licensed Urdu-script instruction/reasoning data, more diverse permissively licensed code data, independent human-authored benchmarks and target-device testing.


## Phase 6 coding-data expansion (2026-12-31)

The Phase 6 importer adds only MBPP's official training task IDs 601–974 from a pinned dataset revision. It does not import the official validation, test, or prompting task IDs. The importer records the source SHA-256, output SHA-256, CC BY 4.0 licence, source revision, and attribution in its report and per-record metadata. The prepared corpus should still be classified by its measured scale and language/domain coverage; adding 374 beginner Python tasks does not make it a universal foundation-model dataset.
