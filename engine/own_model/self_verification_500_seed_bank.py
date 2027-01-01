"""Generate 500 self-verification examples using 50 scenarios x 10 verification methods."""
from __future__ import annotations
import hashlib, json
from pathlib import Path

SCENARIOS = [
("arithmetic_recompute","A billing summary reports subtotal 840, discount 15%, and tax 5% after discount. Independently recompute the final amount and identify the order of operations."),
("unit_conversion","A sensor reports 2.4 kilometres while a second report uses metres. Convert independently and verify whether the comparison uses matching units."),
("boundary_check","A validator accepts values from 10 through 90 inclusive. Check the values 9, 10, 90, and 91 against the stated contract."),
("boolean_truth_table","A permission rule is (is_owner OR is_admin) AND account_active. Evaluate all relevant combinations and verify the decision table."),
("loop_trace","A loop starts at index 1, adds each visited index, and stops before index 5. Trace the exact visited values and independently sum them."),
("state_transition","A task may move from queued to running to completed; failed tasks may retry to queued. Check a proposed transition sequence for illegal edges."),
("data_invariant","A collection must contain unique non-empty identifiers. Inspect a supplied sample with one repeated identifier and one blank identifier; state the violations."),
("sql_aggregation","An order has multiple line items. Verify whether summing after a one-to-many join duplicates order-level totals and propose an independent check."),
("api_idempotency","A client retries the same payment-intent request after a timeout. Verify which stable identifier and persisted state are needed to prevent duplicate effects."),
("file_integrity","A file is written to a temporary path before replacement. Verify the recovery behavior if the process stops before and after the atomic rename."),
("hash_manifest","A release manifest lists file paths and SHA-256 digests. Explain how to verify each file and detect missing, changed, or unexpected files."),
("test_oracle","A function and its test both use the same flawed helper calculation. Explain why the test is not independent and construct a separate oracle."),
("mutation_kill","A mutant changes a strict greater-than comparison to greater-than-or-equal. Design a boundary input that distinguishes original and mutant behavior."),
("rounding","A financial calculation rounds each line before summing. Compare it with summing exact values before rounding and state which policy must govern."),
("sorting_stability","Records are sorted by score while equal scores should retain input order. Verify stability with a minimal counterexample."),
("pagination","An API returns pages while records are inserted between requests. Verify whether offset pagination can skip or repeat rows and what cursor invariant helps."),
("cache_consistency","A local cache stores a derived value and the source record changes. Verify invalidation and stale-read behavior without relying on the same cache."),
("offline_sync","Two offline devices edit the same logical record. Verify conflict detection and ensure the merge does not silently discard either edit."),
("rollback","A multi-step local update fails midway. Verify that either all intended changes persist or a documented recoverable state remains."),
("permission_boundary","A viewer role attempts a write operation through a direct API call. Verify authorization at the trusted boundary, not only in the UI."),
("input_validation","A parser receives empty, malformed, oversized, and valid input. Derive expected outcomes from the declared schema and limits."),
("unicode_normalization","Two visually identical identifiers use different Unicode representations. Verify normalization policy and collision handling."),
("timezone","A timestamp is stored in UTC and displayed locally. Verify conversion using explicit offsets and avoid assuming the device timezone."),
("date_boundary","An event ends exactly at midnight. Verify inclusive/exclusive interval rules and test the instant immediately before and at the boundary."),
("floating_point","A calculation compares decimal values using binary floating point. Verify whether tolerance or decimal arithmetic is required."),
("randomized_test","A randomized test fails intermittently. Verify reproducibility by recording the seed and distinguishing nondeterminism from a true defect."),
("concurrency","Two workers attempt to claim the same pending job. Verify the atomic claim invariant and show how a race would be detected."),
("retry_policy","A request is retried after a transient error. Verify bounded attempts, backoff, and that permanent errors are not retried blindly."),
("resource_cleanup","An operation opens a file and then raises an exception. Verify that the resource is closed on every exit path."),
("exception_mapping","A low-level storage error is converted to a public error response. Verify that sensitive internals are not leaked and the cause remains diagnosable."),
("schema_migration","A migration adds a required field to existing records. Verify the migration path for old data and rollback compatibility."),
("backward_compatibility","A new release changes an optional field's default. Verify old clients and persisted records still produce defined behavior."),
("dependency_graph","A build graph lists prerequisites for modules. Independently verify the order and detect a dependency cycle."),
("cross_file_contract","A caller expects a function to return a typed result while the implementation may return null. Verify the contract across declaration, implementation, and tests."),
("configuration_precedence","A setting can come from defaults, a file, and a command line. Verify the documented precedence with conflicting values."),
("secret_scan","A candidate text file may contain credential-like strings. Verify detection and ensure the audit output does not echo secret contents."),
("privacy_minimization","A diagnostic event includes user content not needed for debugging. Verify which fields are essential and remove unnecessary personal data."),
("backup_restore","A backup is restored into a clean local profile. Verify record counts, hashes, references, and application invariants independently."),
("duplicate_import","An import is run twice with the same source file. Verify stable identity and prove that the second import does not create duplicate records."),
("partial_download","A model or asset download is interrupted. Verify size/hash checks and ensure incomplete files are never treated as ready."),
("model_checkpoint","A checkpoint is proposed for promotion. Verify metadata, evaluation provenance, exact artifact hash, and required gates before promotion."),
("benchmark_leakage","A benchmark example appears in both training and evaluation sets. Verify split isolation and explain how leakage inflates results."),
("metric_denominator","A report shows a percentage but omits its denominator. Reconstruct the count and denominator before accepting the percentage."),
("sample_bias","A test sample contains only easy cases. Verify whether its score supports the broader claim and identify missing strata."),
("confidence_claim","A system reports certainty without calibrated evidence. Verify the supporting observations and replace unsupported certainty with a bounded conclusion."),
("documentation_consistency","A README describes one command while CI runs another. Verify instructions against the actual workflow and identify drift."),
("release_artifact","A release contains a binary and a manifest. Verify that the manifest matches the exact uploaded binary, not a local rebuild."),
("plugin_isolation","A plugin throws during initialization. Verify that the host remains usable and unrelated plugins continue safely."),
("event_order","Events have sequence numbers and timestamps that disagree. Verify which ordering contract is authoritative and detect impossible sequences."),
("decision_proof","A conclusion depends on three premises, one of which is unverified. Verify which part of the conclusion follows and what remains conditional."),
]
METHODS = [
("independent_recompute","Recalculate from raw inputs using a separate method; do not reuse the implementation's helper."),
("invariant_check","State the invariant before evaluating the result, then check it against the final state."),
("boundary_counterexample","Construct the smallest input at or around the boundary that could falsify the claim."),
("second_representation","Transform the data into a different representation and compare the independently derived result."),
("negative_control","Use an input that must not satisfy the condition and verify that the system rejects it."),
("provenance_trace","Trace each conclusion to its source record, version, timestamp, and transformation."),
("failure_injection","Consider a controlled interruption at a safe test boundary and verify the recovery invariant."),
("cross_layer_check","Compare the contract across caller, implementation, persistence layer, and test."),
("uncertainty_audit","Separate proven facts, assumptions, missing evidence, and conclusions that cannot yet be made."),
("regression_guard","Turn the discovered risk into a focused regression test with an explicit expected outcome."),
]

def build_seed_bank():
    rows=[]
    for si,(scenario,problem) in enumerate(SCENARIOS):
        for mi,(method,method_text) in enumerate(METHODS):
            n=si*len(METHODS)+mi+1
            prompt=(f"Self-verification case {n:03d} — {scenario}; method: {method}. "
                    f"Problem: {problem} Verification method: {method_text} "
                    "Work only from the facts stated. Show the independent check step by step, "
                    "identify the invariant or oracle, state the expected result, and explain what "
                    "evidence would falsify your conclusion. If an input value is missing, name it "
                    "instead of inventing it. Do not claim code was executed.")
            solution=(f"Apply {method}: {method_text} For {scenario}, first extract the stated inputs "
                      "and assumptions; perform a check independent of the original result; compare "
                      "against the declared invariant; report pass, fail, or insufficient evidence. "
                      "Do not infer runtime success without execution evidence.")
            explanation=(f"This example trains self-verification through {method} on {scenario}. "
                         "A valid answer must distinguish independent evidence from repeating the "
                         "original claim and must expose uncertainty.")
            text=f"Category: self-verification\nScenario: {scenario}\nMethod: {method}\n{prompt}\n{solution}"
            key=f"{scenario}|{method}|{prompt}"
            rows.append({
                "task_id":"vip-self-verify-"+hashlib.sha256(key.encode()).hexdigest()[:20],
                "category":"self-verification","dimension":method,"scenario":scenario,
                "verification_method":method,"locale":"en","language":"english-or-other",
                "task_mode":"independent-self-verification","prompt":prompt,"text":text,
                "solution":solution,"expected_answer":solution,"explanation":explanation,
                "source":"MY OWN VIP AI CODE STUDIO project-authored self-verification expansion",
                "source_type":"project-authored-synthetic","license":"CC0-1.0"
            })
    assert len(rows)==500 and len({r["task_id"] for r in rows})==500
    return rows

def main():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--output",required=True)
    args=p.parse_args()
    out=Path(args.output); out.parent.mkdir(parents=True,exist_ok=True)
    rows=build_seed_bank()
    out.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")
    print(json.dumps({"generated":len(rows),"skill":"self-verification","scenarios":len(SCENARIOS),"methods":len(METHODS)}))

if __name__=="__main__":
    main()
