"""Regression tests for the Phase 6 full-audit workflow's inline collector setup."""
from __future__ import annotations

import ast
import textwrap
from pathlib import Path


WORKFLOW = (
    Path(__file__).resolve().parents[2]
    / ".github"
    / "workflows"
    / "cc0-full-audit.yml"
)


def _collector_script() -> tuple[str, ast.Module]:
    workflow = WORKFLOW.read_text(encoding="utf-8")
    marker = "from own_model.phase6_license_audit import collect_licences"
    marker_at = workflow.index(marker)
    heredoc_at = workflow.rfind("python - <<'PY'", 0, marker_at)
    if heredoc_at < 0:
        raise AssertionError("licence collector must live in a Python heredoc")
    script_start = workflow.index("\n", heredoc_at) + 1
    script_end = workflow.index("\n          PY", marker_at)
    source = textwrap.dedent(workflow[script_start:script_end])
    return source, ast.parse(source)


def _top_level_statement_index(tree: ast.Module, predicate) -> int:
    for index, statement in enumerate(tree.body):
        if predicate(statement):
            return index
    raise AssertionError("required statement was not found in the audit script")


def _assigns(name: str):
    return lambda node: (
        isinstance(node, (ast.Assign, ast.AnnAssign))
        and any(
            isinstance(target, ast.Name) and target.id == name
            for target in (
                node.targets if isinstance(node, ast.Assign) else [node.target]
            )
        )
    )


def test_full_audit_initializes_token_and_licence_directory_before_collection():
    source, tree = _collector_script()
    token_index = _top_level_statement_index(tree, _assigns("token"))
    licence_dir_index = _top_level_statement_index(tree, _assigns("licence_dir"))
    collector_index = _top_level_statement_index(
        tree,
        lambda node: isinstance(node, ast.Assign)
        and isinstance(node.value, ast.Call)
        and isinstance(node.value.func, ast.Name)
        and node.value.func.id == "collect_licences",
    )

    assert token_index < collector_index
    assert licence_dir_index < collector_index
    assert 'os.environ.get("GH_TOKEN", "").strip()' in source
    assert 'Path("artifacts/cc0-full-audit/licenses")' in source
    assert "if not token:" in source
    assert "licence_dir.mkdir(parents=True, exist_ok=True)" in source


def test_full_audit_uses_bounded_rate_limit_recovery_and_never_trains():
    source, _ = _collector_script()
    workflow_text = WORKFLOW.read_text(encoding="utf-8")
    assert "max_total_rate_limit_wait_seconds=10800" in source
    assert "cancel-in-progress: true" in workflow_text
    assert "Dataset scan progress:" in workflow_text
    assert '"training_started": False' in source
    assert '"training_eligible": False' in source
    assert 'retryable_transient' in workflow_text
    assert 'steps.licence-status.outputs.retry == \'true\'' in workflow_text
