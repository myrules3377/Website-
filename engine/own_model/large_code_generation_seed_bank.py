"""One hundred project-authored prompts for large, multi-file code generation."""
from __future__ import annotations
import hashlib, json
from pathlib import Path

SOURCE = "MY OWN VIP AI CODE STUDIO original large-code-generation curriculum"
LICENSE = "CC0-1.0"
DOMAINS = [["offline-first desktop code editor","local project files, syntax-aware editing, autosave, tabs, recovery, keyboard shortcuts"],["Android media library app","local media indexing, playback queues, metadata, permissions, background-safe lifecycle"],["privacy-focused notes workspace","encrypted local storage design, search, tags, export, autosave, conflict-safe recovery"],["multi-module task management system","projects, assignments, deadlines, filtering, role-aware views, audit history"],["local inventory and billing system","stock movements, invoices, returns, reports, validation, import and export"],["developer API service","versioned endpoints, authentication boundaries, schema validation, rate limits, migrations"],["plugin-based automation workbench","plugin contracts, lifecycle isolation, permissions, task queue, local logs"],["educational learning platform","lessons, quizzes, progress tracking, accessibility, offline content cache"],["file conversion and organization utility","streaming file handling, format validation, batch operations, safe temp files"],["2D strategy game with editor","game loop, deterministic simulation, save slots, level editor, input mapping"]]
DIMENSIONS = [["architecture-first delivery","Start with system boundaries, module contracts, data flow and dependency direction; then implement every module."],["test-driven implementation","Define unit, integration and end-to-end tests first; implement until the acceptance suite passes."],["security-focused implementation","Threat-model inputs, storage, permissions and trust boundaries; use safe defaults and add security tests."],["performance-focused implementation","Set realistic performance budgets, profile likely bottlenecks and avoid premature complexity."],["accessibility-focused implementation","Include keyboard navigation, semantic controls, readable contrast, screen-reader labels and accessibility tests."],["robust error recovery","Design cancellation, retries where safe, rollback, corrupted-state recovery and actionable error reporting."],["maintainability and documentation","Use clear module boundaries, typed interfaces, setup instructions, architecture notes and troubleshooting docs."],["offline-first behavior","Keep core workflows local, define explicit sync boundaries if needed, and ensure core features work without network access."],["migration and backward compatibility","Plan schema/version migrations, preserve existing user data and test upgrades from older states."],["observability and release readiness","Add structured local logs, diagnostics, configuration validation, packaging steps and release checklist."]]

def build_seed_bank():
    rows = []
    for domain_index, (domain, features) in enumerate(DOMAINS):
        for dimension_index, (dimension, guidance) in enumerate(DIMENSIONS):
            prompt = (
                f"Build a production-minded, complete {domain}. Core scope: {features}. "
                f"Delivery emphasis: {dimension}. {guidance} "
                "Write a coherent multi-file codebase, not a tiny demo or pseudocode. "
                "For a genuinely large project, support a codebase of up to approximately 5,000 lines "
                "across appropriately separated files when the requirements justify that size; do not pad "
                "with filler or duplicate code. First state assumptions and architecture, show the full "
                "repository tree, then provide every required source/config/test/documentation file with "
                "complete contents. Include input validation, error handling, secure defaults, edge cases, "
                "automated tests, build/run instructions and acceptance criteria. Preserve existing data "
                "and backward compatibility where relevant. Do not claim tests passed unless actually run. "
                "If output limits prevent one response, split into numbered, dependency-ordered parts and "
                "maintain a file manifest so no files are omitted."
            )
            solution = (
                "Expected engineering response: requirements and assumptions; architecture and module "
                "contracts; repository tree; complete implementation for each listed file; automated "
                "unit/integration tests; security and error-handling coverage; setup/build/run documentation; "
                "acceptance checklist; explicit unverified items. The implementation must be internally "
                "consistent and avoid placeholder functions, fake test results, filler lines and duplicated modules."
            )
            expected = (
                "A complete multi-file project package with architecture, file manifest, implementation, "
                "tests, documentation and honest verification status; project scope determines whether "
                "approximately 5,000 lines are warranted, never an arbitrary line-count padding target."
            )
            canonical = "\n".join((prompt, solution, expected, str(domain_index), str(dimension_index)))
            rows.append({
                "task_id": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
                "prompt": prompt, "text": "Category: large-code-generation\nPrompt: "+prompt+"\nExpected engineering approach: "+solution+"\nExpected deliverable: "+expected,
                "solution": solution, "expected_answer": expected, "explanation": guidance,
                "category": "large-code-generation", "locale": "en", "language": "en",
                "source": SOURCE, "license": LICENSE, "source_type": "project-authored-synthetic",
                "generator_version": "1.0.0-large-code-generation"
            })
    if len(rows) != 100 or len({row["task_id"] for row in rows}) != 100:
        raise ValueError("Large-code-generation bank must contain 100 unique prompts")
    return rows

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = build_seed_bank()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(json.dumps(row, ensure_ascii=False)+"\n" for row in rows), encoding="utf-8")
    print(json.dumps({"records": len(rows), "skill": "large-code-generation", "unique_prompts": len({r["task_id"] for r in rows})}, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())