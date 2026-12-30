# Phase 5 Fresh Investigation — Root Causes and Verified Limits

## Confirmed defects found in the previous failed training run

1. **False-positive Python syntax validation.** The benchmark used `ast.parse()`. Python's AST parser can construct an AST for a function with duplicate parameter names, even though the Python compiler rejects it. The previous checkpoint output `def clamp(value, low, low, high):` was incorrectly reported as syntax-passing.
2. **Training prompt/target mismatch.** Twenty Python examples asked for `add_<index>()` but their completion defined `add()`. This is contradictory supervision and can teach the model to ignore the requested identifier.
3. **HTML/CSS benchmark checks were incomplete.** The HTML and CSS tasks were labelled as plain text, so the benchmark did not apply markup/style syntax checks. These tasks now use explicit `html` and `css` validators.
4. **CSS numeric-value coverage was weak.** The curriculum had very few .panel examples for exact numeric padding values. Added varied, parameter-aligned examples over several values; the expected value is derived from each prompt.
5. **A stale test assertion failed after validator coverage was improved.** The test expected the old `text` language label. It has been updated to require the new `html` and `css` labels.

## Fixes committed to this Phase 5 branch

- Python generated code is checked with `compile(...)`, which catches duplicate argument names without executing the generated code.
- Added regression tests for duplicate Python parameters, mismatched HTML tags, malformed CSS declarations and unbalanced CSS blocks.
- Added balanced-tag checking for HTML and structural/declaration checking for CSS.
- Changed the two HTML/CSS benchmark task language labels so those validators actually run.
- Corrected the Python `add_<index>` target/completion mismatch.
- Expanded the original generated coding curriculum from 650 to 666 unique examples, including varied CSS padding values and prompt-to-target consistency tests.
- Updated the stale benchmark-language test expectation.

## Confirmed architecture limits in the current main website

These are not fixed by the Phase 5 validator/curriculum patch and must not be represented as completed features:

- The main **Build offline project** action calls deterministic built-in templates. Its assistant message explicitly identifies the result as a template, not trained-model output.
- The separate **Run task on my model** action generates a raw `model-output.md` draft; it does not yet autonomously create and validate a complete multi-file project.
- The current browser UI exposes only 16, 32 or 64 generated tokens per request. The browser runtime enforces a 64-token maximum and uses a 192-token model context in the current Phase 5 training configuration.
- The current browser forward pass recomputes the supplied sequence for each generated token; it does not implement an incremental browser-side KV cache.
- The current project diagnostics are limited offline static checks, not full language compilers, dependency installation, platform builds, runtime tests or security certification.
- The Android/Flutter/iOS/desktop/backend scaffolds in the repository are starter templates, not complete production implementations.

## Release gate

No new model is approved for bundling or deployment unless both independent from-scratch training checkpoints pass the held-out coding benchmark, all CI/backend/frontend tests pass, export/package checks pass, and the resulting live website build is verified. A five-task benchmark is only a starter gate; it is not proof of professional or error-free coding ability.
