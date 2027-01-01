from own_model.skill_quota_audit import audit_records


def test_quota_audit_reports_per_skill_deficits_and_never_claims_training():
    policy = {
        "policy_version": "test",
        "source_policy": "project-authored-only",
        "minimum_records_per_skill": 2,
        "target_records_per_skill": 3,
        "skills": [{"id": "alpha", "group": "coding"}, {"id": "beta", "group": "reasoning"}],
    }
    records = [
        {"category": "alpha", "text": "one", "source": "project", "license": "CC0-1.0"},
        {"category": "alpha", "text": "two", "source": "project", "license": "CC0-1.0"},
        {"category": "beta", "text": "three", "source": "project", "license": "CC0-1.0"},
    ]
    report = audit_records(records, policy)
    assert report["status"] == "BLOCKED"
    assert report["skill_quotas"]["alpha"]["minimum_met"] is True
    assert report["skill_quotas"]["beta"]["minimum_deficit"] == 1
    assert report["total_minimum_records"] == 4
    assert report["training_enabled"] is False
    assert report["model_learning_claim"] is False


def test_quota_audit_excludes_duplicate_and_non_cc0_records():
    policy = {
        "policy_version": "test",
        "source_policy": "project-authored-only",
        "minimum_records_per_skill": 1,
        "target_records_per_skill": 1,
        "skills": [{"id": "alpha", "group": "coding"}],
    }
    records = [
        {"category": "alpha", "text": "same text", "source": "project", "license": "CC0-1.0"},
        {"category": "alpha", "text": "same text", "source": "project", "license": "CC0-1.0"},
        {"category": "alpha", "text": "external", "source": "external", "license": "MIT"},
    ]
    report = audit_records(records, policy)
    assert report["accepted_unique_records"] == 1
    assert report["duplicate_records"] == 1
    assert report["rejected_records"] == 1
    assert report["status"] == "BLOCKED"
