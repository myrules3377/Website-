# Answer authoring and verification contract

Every answer packet must contain:
- `skill_id`: canonical ID from `ALL_SKILLS_MASTER_REGISTRY.json`
- `prompt`: complete, unambiguous question with concrete inputs
- `answer`: complete expected answer (not only acceptance criteria)
- `explanation`: concise, step-by-step rationale
- `verification_method`: one of `reference_expression`, `executable_test`, `rubric_review`, `independent_human_review`
- `answer_expression`: required for `reference_expression`; restricted integer arithmetic only
- `rubric`: required for open-ended review methods

## Status meanings
- `VERIFIED`: independent bounded arithmetic recomputation matched the answer.
- `FAILED`: the reference expression failed or computed a different answer.
- `REVIEW_REQUIRED`: open-ended answer needs documented human review.
- `PENDING`: method/evidence is not independently verified by this tool.
- `MISSING_*`: required prompt, answer, or explanation is absent.

The validator does not execute arbitrary curriculum code, accept self-reported test success as proof, infer answers from rubrics, certify ownership/licensing, or start training. Code examples require a separate isolated execution harness; conceptual/design answers require documented human review. Training remains blocked until the master registry is fully covered and all quality, provenance, privacy, split, and workflow gates pass.

## Run
From the `engine` directory:

```bash
PYTHONPATH=. python -m own_model.answer_verification \
  --input path/to/answer-packets.jsonl \
  --registry own_model/ALL_SKILLS_MASTER_REGISTRY.json \
  --output path/to/answer-audit.json
PYTHONPATH=. pytest -q tests/test_answer_verification.py
```
