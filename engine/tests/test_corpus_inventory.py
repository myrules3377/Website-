from pathlib import Path

from own_model.corpus_inventory import audit_corpora


def test_tracked_corpora_are_inventoried_without_false_training_approval():
    project_root = Path(__file__).resolve().parents[2]
    report = audit_corpora(project_root)

    assert report["jsonl_errors"] == []
    assert report["tracked_jsonl_files"] >= 20
    assert report["tracked_records"] > 20_000
    assert report["registered_skills"] == 28
    assert report["verified_answer_packets"] == 13
    assert report["answer_packet_status_counts"] == {"VERIFIED": 13}
    assert report["provenance"]["records_with_source_and_license"] == report["tracked_records"]
    assert report["provenance"]["records_missing_source"] == 0
    assert report["provenance"]["records_missing_license"] == 0
    assert report["provenance"]["non_project_source_declarations"] == 0
    assert report["gates"]["provenance_and_licence_review"] == "PASS_PROJECT_ORIGIN_METADATA_COMPLETE"
    assert report["skills_with_independently_verified_answer_packets"] < 28
    assert report["gates"]["corpus_inventory"] == "PASS"
    assert report["gates"]["all_skill_answer_coverage"] == "PENDING"
    assert report["gates"]["user_review_attestation"] == "PASS_USER_ATTESTED"
    assert report["gates"]["independent_human_review"] == "USER_ATTESTED_NOT_INDEPENDENT"
    assert report["gates"]["provenance_and_licence_review"] == "PENDING"
    assert report["gates"]["comprehensive_training_eligibility"] == "BLOCKED"
    assert report["training_eligible"] is False
