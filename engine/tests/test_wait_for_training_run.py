from own_model import wait_for_training_run as selector


def test_related_commit_accepts_training_commit_after_verification(monkeypatch):
    relations = {
        ("training-older", "verification"),
        ("verification", "training-newer"),
    }
    monkeypatch.setattr(
        selector,
        "is_ancestor",
        lambda candidate, current: (candidate, current) in relations,
    )

    assert selector.commits_are_related("training-newer", "verification")
    assert selector.commits_are_related("training-older", "verification")
    assert not selector.commits_are_related("unrelated", "verification")


def test_choose_compatible_run_accepts_successful_run_on_descendant_commit(monkeypatch):
    relations = {
        ("verification", "training-newer"),
    }
    monkeypatch.setattr(
        selector,
        "is_ancestor",
        lambda candidate, current: (candidate, current) in relations,
    )
    expected = {
        "id": 52917837838,
        "event": "push",
        "head_sha": "training-newer",
        "status": "completed",
        "conclusion": "success",
    }
    runs = [
        {"id": 1, "event": "schedule", "head_sha": "training-newer"},
        {"id": 2, "event": "push", "head_sha": "unrelated"},
        expected,
    ]

    assert selector.choose_compatible_run(runs, "verification") is expected


def test_choose_compatible_run_rejects_unrelated_commit(monkeypatch):
    monkeypatch.setattr(selector, "is_ancestor", lambda candidate, current: False)
    runs = [{"id": 3, "event": "push", "head_sha": "unrelated"}]

    assert selector.choose_compatible_run(runs, "verification") is None
