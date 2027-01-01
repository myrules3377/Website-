from own_model.skill_quality_audit import audit_quality


def test_quality_audit_flags_template_only_data_and_reports_missing_skills():
    profiles = {
        "profile_version": "test",
        "minimum_distinct_prompt_archetypes_per_skill": 2,
        "minimum_distinct_solution_structures_per_skill": 2,
        "skills": {"alpha": ["arithmetic", "validation"], "beta": ["edge cases"]},
    }
    rows = [
        {"category": "alpha", "prompt": "Add 3 and 4", "solution": "print(3 + 4)", "solution_language": "python"},
        {"category": "alpha", "prompt": "Add 8 and 9", "solution": "print(8 + 9)", "solution_language": "python"},
        {"category": "alpha", "prompt": "Sort values [3, 4]", "solution": "print(sorted([3, 4]))", "solution_language": "python"},
    ]
    report = audit_quality(rows, profiles)
    assert report["skill_count"] == 2
    assert report["skills"]["alpha"]["distinct_prompt_archetypes_observed"] == 2
    assert report["skills"]["alpha"]["distinct_solution_structures_observed"] == 2
    assert report["skills"]["alpha"]["status"] == "PASS"
    assert report["skills"]["beta"]["status"] == "NEEDS_DIVERSITY"
    assert report["training_enabled"] is False


def test_quality_audit_counts_unknown_categories_separately():
    profiles = {
        "profile_version": "test",
        "minimum_distinct_prompt_archetypes_per_skill": 1,
        "minimum_distinct_solution_structures_per_skill": 1,
        "skills": {"alpha": ["input validation"]},
    }
    report = audit_quality(
        [{"category": "not-registered", "prompt": "x", "solution": "y"}],
        profiles,
    )
    assert report["unrecognized_records"] == 1
    assert report["skills"]["alpha"]["records"] == 0


def test_quality_audit_reads_category_from_legacy_curriculum_text():
    profiles = {
        "profile_version": "test",
        "minimum_distinct_prompt_archetypes_per_skill": 1,
        "minimum_distinct_solution_structures_per_skill": 1,
        "skills": {"ethical-cybersecurity-defensive": ["defensive review"]},
    }
    row = {
        "text": "Category: ethical-cybersecurity-defensive\nLesson: safe-review\nTask: Review a local configuration.",
        "prompt": "Review a local configuration.",
        "solution": "Document defensive findings.",
        "solution_language": "text",
    }
    report = audit_quality([row], profiles)
    assert report["unrecognized_records"] == 0
    assert report["skills"]["ethical-cybersecurity-defensive"]["records"] == 1
