# Additional CC0 coding dataset candidates — Phase 6

Status: RESEARCH SHORTLIST ONLY. None of these sources is approved for training yet.

The Hub's licence badge or a dataset-card declaration is useful evidence, but it is not a substitute for checking the upstream source, actual records, provenance, privacy, and licence chain. Keep each source pending until the review gate is satisfied.

| Candidate | Published licence claim | Size / scope stated by source | Potential role | Current decision |
|---|---|---|---|---|
| [KoalaAI/GitHub-CC0](https://huggingface.co/datasets/KoalaAI/GitHub-CC0) | Hub metadata CC0-1.0; card says source repositories are CC0 or Unlicense | 1,076,617 rows; 9,000 repositories; 2.53 GB; Python, JS, Java, C#, C++, Ruby, PHP, Go, Swift, Rust | Main code-language corpus candidate | PENDING per-repository licence and content audit |
| [sapbot/coderppl](https://huggingface.co/datasets/sapbot/coderppl) | CC0 1.0 stated on dataset page | 9,324 lines of code across 24 files and 5 languages | Small held-out code perplexity/evaluation set, not a foundation corpus | PENDING upstream source and split-leakage review |
| [libalpm64/mojo-programming](https://huggingface.co/datasets/libalpm64/mojo-programming) | CC0-1.0 metadata | 1K–10K examples; Mojo documentation, GitHub issues and curated instruction examples | Optional Mojo-specific instruction supplement | PENDING upstream documentation/issues rights and data-quality review |
| [LorenzH/juliet_test_suite_c_1_3](https://huggingface.co/datasets/LorenzH/juliet_test_suite_c_1_3) | CC0-1.0 metadata | NIST Juliet C/C++ test-suite cases; 100K–1M size category | Narrow C/C++ debugging and defect-detection evaluation | PENDING confirmation of original suite terms, safe filtering, and provenance |
| [Phips/dense-reasoning-coding-1k](https://huggingface.co/datasets/Phips/dense-reasoning-coding-1k) | CC0-1.0 metadata | 1K–10K English coding/reasoning examples | Small reasoning-SFT candidate | PENDING upstream licence chain: card says derived from IIGroup/X-Coder-SFT-376k |
| [romcmu863/code-dataset](https://huggingface.co/datasets/romcmu863/code-dataset) | CC0-1.0 stated on dataset card | 6 demo examples; Python, JavaScript, Java | Schema/format experiment only | NOT USEFUL for training scale; provenance and quality still unverified |

## Explicit exclusions / warnings

- [XythicK/CodeReasoningPro](https://huggingface.co/datasets/XythicK/CodeReasoningPro): search results show conflicting licence declarations (Hub metadata says MIT while the card text claims CC0). Do not import until the publisher resolves the discrepancy in the canonical dataset metadata and documents the upstream source rights.
- [bigcode/the-stack-v2](https://huggingface.co/datasets/bigcode/the-stack-v2): not a CC0 dataset; it contains multiple original licences and has separate access/training conditions. It is not part of this CC0 shortlist.
- [CodedotAI/code_clippy_github](https://huggingface.co/datasets/CodedotAI/code_clippy_github): mixed repository licences; not a CC0-only source.

## Integration rules

1. Do not merge these candidates into one generic source or claim one CC0 badge covers every record.
2. Store the actual SPDX licence per record and retain source repository URL, immutable revision, file path, and attribution/provenance.
3. Exclude every record whose licence cannot be verified as CC0-1.0 or Unlicense for the intended use.
4. Keep train, validation, and test repositories disjoint; deduplicate by normalized content and repository identity.
5. Use source-code corpora for code-language pretraining, and separate instruction/reasoning examples for SFT. Do not treat raw code as evidence of instruction-following ability.
6. Keep benchmark/evaluation datasets out of training to prevent leakage.
7. Do not start or resume model training until the approved corpus meets the repository's immutable unique-record floors and all quality/privacy gates.

## Research evidence

- GitHub-CC0 page and card: https://huggingface.co/datasets/KoalaAI/GitHub-CC0
- CoderPPL: https://huggingface.co/datasets/sapbot/coderppl
- Mojo programming: https://huggingface.co/datasets/libalpm64/mojo-programming
- Juliet test suite: https://huggingface.co/datasets/LorenzH/juliet_test_suite_c_1_3
- Dense reasoning coding: https://huggingface.co/datasets/Phips/dense-reasoning-coding-1k
- Small demo corpus: https://huggingface.co/datasets/romcmu863/code-dataset
