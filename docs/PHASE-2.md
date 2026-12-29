# Phase 2 — Advanced AI + Large Project Generation

## Current implementation
- Prompt-to-project workflow in the web IDE.
- Target selection for Web, Python, Android/Kotlin, Full-stack and Desktop projects.
- Local model instructed to return a structured multi-file JSON project.
- Backend validation for safe relative paths, duplicate paths, file count and aggregate size.
- Generated files are loaded into the editor for review.
- Explicit save-all action writes the reviewed files to the local workspace.
- Existing single-file generation remains available.

## Current limits
- Model weights and inference runtime are not bundled. A compatible local OpenAI-style model server must be running.
- Project quality depends on the installed model and available context.
- Generation returns a starter project, not proof of a production-ready or tested application.
- Generated code is not executed by the engine.
- Real Android builds, emulation, dependency installation, and end-to-end device testing are future work.

## Verification checklist
1. Frontend strict typecheck, tests and production build.
2. Backend tests for project generation, path safety, duplicate/size validation and workspace behavior.
3. Repeat both verification passes after any fix.
4. Run an actual local model against representative Web, Python and Android prompts.
5. Test the hosted interface-to-phone-local-engine connection on the target Android device.
