# MY OWN Coding Model — Product and Engineering Specification

## Product goal
Build an original coding assistant that converts natural-language software requirements into complete, reviewable software projects. The primary interaction languages are Roman Urdu, English, Urdu, and mixed Roman Urdu + English in the same sentence.

Example input:
"Mujhe VIP video player app bana do, gallery, audio player aur dark gold theme ke sath."

Expected behavior:
1. Detect the user's language mix without requiring a language switch.
2. Extract app type, features, platform, design, data, and constraints.
3. Ask focused clarification questions only for missing requirements that materially affect implementation.
4. Produce a structured project plan and file manifest.
5. Generate source files, tests, assets/configuration references, and build instructions.
6. Run available static checks/tests, diagnose failures, and propose/apply fixes.
7. Package the complete project as a ZIP with a README and reproducible build steps.

## Language requirements
- Roman Urdu (primary conversational mode)
- English
- Urdu script
- Mixed Roman Urdu + English, including technical vocabulary and spelling variations
- Preserve technical identifiers and code keywords in their canonical form.
- Do not translate filenames, API names, package identifiers, or programming syntax.

## Coding capabilities
- Web: HTML, CSS, JavaScript/TypeScript, React, backend services, APIs.
- Mobile: Android/Kotlin and Flutter project scaffolds and source.
- Backend: Python and Node.js services, database schemas, authentication integrations.
- Project operations: multi-file editing, dependency/configuration setup, tests, debugging, ZIP export.
- APK/AAB: generate Android build-ready project source and documented build workflow. Producing a signed installable APK requires a real Android build environment and signing configuration; do not claim an APK exists until the build artifact is produced and verified.

## Original model requirements
- No third-party pretrained model weights and no hosted AI API as a hidden substitute for the claimed original model.
- Architecture, tokenizer, initialization, training loop, checkpoint format, inference runtime, and evaluation must be implemented and documented.
- All model weights must originate from the project's declared random initialization and subsequent training.
- Training data must have documented sources and usage rights; do not scrape private data or secrets.
- Evaluate Roman Urdu, English, Urdu-script, and mixed-language prompts separately.
- Measure code validity, build/test pass rate, instruction adherence, and hallucinated dependency/configuration rate.
- Keep a transparent model/runtime status screen. A generic OpenAI-compatible endpoint is not proof that the project's own model is running.

## Compute and deployment reality
A useful coding model requires substantial high-quality code data, GPU compute, memory, and repeated evaluation. A small randomly initialized model can be built and trained as an educational prototype, but it will not immediately match advanced commercial coding models. Internet hosting can provide remote inference, but it still requires a server with suitable compute and an operating budget. GitHub Pages is a static frontend host, not an AI inference server.

## Safety and reliability
"Unlimited" cannot mean unrestricted or guaranteed error-free. The system must retain safeguards against harmful or unauthorized use, protect secrets, validate generated paths and commands, and require user review for consequential operations. It should support large projects within explicit compute, context, storage, and execution quotas, and report those limits honestly.

## Acceptance criteria
- A mixed Roman Urdu/English app request is understood and converted into a structured requirements object.
- The model generates a multi-file project, not just a single code snippet.
- Generated project includes a README and build/test instructions.
- Automated checks run and report actual results.
- ZIP export contains all required project files and excludes secrets/cache/build clutter.
- The runtime identifies whether the original trained model is genuinely loaded.
- No "complete", "APK built", or "model ready" claim without corresponding verified evidence.
