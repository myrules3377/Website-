from unittest.mock import MagicMock, patch

from own_model import wait_for_training_run as selector


def test_list_training_runs_does_not_hide_exact_sha_behind_branch_filter():
    response = MagicMock()
    response.__enter__.return_value.read.return_value = b'{"workflow_runs": []}'
    with patch.object(selector.urllib.request, "urlopen", return_value=response) as mocked:
        assert selector.list_training_runs("owner/repo", "stale-branch-name", "token") == []
    request = mocked.call_args.args[0]
    assert "branch=" not in request.full_url
    assert "per_page=100" in request.full_url


def test_choose_compatible_run_requires_exact_commit_sha():
    expected = {
        "id": 52917837838,
        "event": "push",
        "head_sha": "verification",
        "status": "completed",
        "conclusion": "success",
    }
    runs = [
        {"id": 1, "event": "push", "head_sha": "older-ancestor"},
        {"id": 2, "event": "push", "head_sha": "newer-descendant"},
        {"id": 3, "event": "pull_request", "head_sha": "verification"},
        expected,
    ]

    assert selector.choose_compatible_run(runs, "verification") is expected


def test_choose_compatible_run_rejects_related_but_different_commit():
    runs = [
        {"id": 1, "event": "push", "head_sha": "older-ancestor"},
        {"id": 2, "event": "push", "head_sha": "newer-descendant"},
    ]

    assert selector.choose_compatible_run(runs, "verification") is None


def test_choose_compatible_run_ignores_schedule_and_unknown_events():
    runs = [
        {"id": 1, "event": "schedule", "head_sha": "verification"},
        {"id": 2, "event": "repository_dispatch", "head_sha": "verification"},
    ]

    assert selector.choose_compatible_run(runs, "verification") is None
