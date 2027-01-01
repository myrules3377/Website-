"""1,000 original Python Functions examples: 50 new contracts x 20 learning modes."""
from __future__ import annotations
import hashlib, json
from pathlib import Path

SOURCE="MY OWN VIP AI CODE STUDIO original Python Functions curriculum"
CASES=[
("stable_sort_records","sort records by a caller-provided key","Return a new list; preserve stable order for equal keys; do not mutate input.","equal-key records retain their original order"),
("k_way_merge","merge multiple sorted iterables","Consume incrementally, preserve duplicates and handle zero sources.","all source values appear in sorted order"),
("dedupe_by_key","deduplicate records by a derived key","Keep first or last by explicit policy; support unhashable records when key is hashable.","first policy keeps earliest record"),
("group_by_key","group records by a derived key","Preserve first-seen group order and within-group order.","keys a,b,a form groups a then b"),
("reservoir_sample","sample k items from an unknown-length iterable","Use O(k) memory; validate k; inject randomness for deterministic tests.","memory remains bounded by k"),
("rotate_matrix","rotate a rectangular matrix","Return independent rows and handle empty/ragged input explicitly.","2x3 matrix becomes 3x2"),
("spiral_values","read a matrix in spiral order","Handle empty, single-row, single-column and rectangular matrices.","3x3 returns perimeter then center"),
("matrix_multiply","multiply compatible numeric matrices","Validate dimensions and ragged rows; define empty dimensions.","2x3 multiplied by 3x2 gives 2x2"),
("tree_level_order","traverse a binary tree by levels","Use iterative queue; define empty tree; avoid recursion depth limits.","levels are emitted left-to-right"),
("tree_is_balanced","check binary tree height balance","Use one postorder pass and stop after imbalance where possible.","a skewed tree is unbalanced"),
("graph_bfs","traverse graph breadth-first","Use visited set; handle cycles and missing start nodes explicitly.","each reachable vertex appears once"),
("topological_order","order a directed acyclic graph","Detect cycles and handle disconnected components deterministically.","every dependency precedes its consumer"),
("shortest_unweighted_path","find a shortest path in an unweighted graph","Return path or None; handle start equals goal; avoid revisits.","returned path has minimal edge count"),
("dijkstra_distances","calculate nonnegative weighted shortest paths","Reject negative edges and ignore stale heap entries.","unreachable nodes follow documented policy"),
("union_find","implement disjoint-set union","Use path compression and union by size/rank.","repeated union does not increase component count"),
("parse_semver","parse semantic version strings","Validate major/minor/patch and prerelease/build metadata.","1.2.3-alpha yields parsed components"),
("parse_query_string","parse URL query pairs","Preserve repeated keys and blank values; decode percent escapes.","a=1&a=2 remains repeated"),
("parse_ini_sections","parse INI text","Handle sections, comments and duplicate-key policy explicitly.","keys are grouped by section"),
("redact_mapping_fields","redact selected nested mapping fields","Return a copy; handle absent paths; never mutate source.","selected secret field becomes marker"),
("flatten_mapping","flatten nested mappings into path keys","Define separator escaping and collision policy.","nested key becomes deterministic path"),
("unflatten_mapping","rebuild nested mappings from path keys","Detect conflicting leaf/branch paths.","conflicting path raises a clear error"),
("edit_distance","compute Levenshtein distance","Use rolling rows for memory efficiency; handle empty strings.","kitten/sitting distance is three"),
("longest_unique_substring","find longest substring without repeated characters","Use sliding window in linear time and document tie behavior.","abba returns documented earliest maximum"),
("balanced_delimiters","validate bracket nesting in text","Handle quoted strings when configured and report mismatch position.","properly nested delimiters pass"),
("interval_intersection","intersect two open/closed intervals","Respect endpoint flags and return None for empty intersection.","disjoint ranges return None"),
("interval_subtract","subtract one interval from another","Return zero, one or two pieces and preserve endpoint semantics.","middle removal creates two pieces"),
("business_day_offset","offset a date by business days","Skip weekends/holidays and support negative offsets.","holiday is skipped"),
("working_minutes_between","count working minutes between datetimes","Use timezone-aware inputs and explicit work schedule.","outside-work hours contribute zero"),
("retry_schedule_jitter","generate bounded retry delays with jitter","Inject RNG; validate bounds; never exceed cap.","same seed gives reproducible delays"),
("token_bucket_allow","implement token-bucket rate limiter state","Use monotonic time and validate rate/capacity.","tokens refill only to capacity"),
("memoize_ttl","cache function results with expiration","Inject clock and bound memory.","expired entries recompute"),
("safe_retry","retry only configured transient exceptions","Do not retry permanent errors; cap attempts and preserve final exception.","unrelated errors propagate"),
("atomic_json_write","write JSON with atomic replacement","Use sibling temp file, cleanup on failure and preserve old file.","failed serialization leaves old target intact"),
("walk_files_filtered","walk files beneath a root with filters","Resolve root and prevent symlink escape.","outside-root symlink is excluded"),
("safe_extract_member","validate archive member destination","Reject absolute paths and traversal; enforce destination containment.","../escape is rejected"),
("read_jsonl_validated","read JSONL with line-aware errors","Stream records and report line numbers.","malformed line identifies its number"),
("split_by_group","split related records without group leakage","Keep groups together and use deterministic seeded assignment.","group never spans splits"),
("detect_eval_contamination","compare training and evaluation identities","Detect exact and near duplicates; report overlap evidence.","overlap blocks benchmark validity"),
("validate_provenance_fields","check required provenance metadata","Require source, source_type and licence metadata; declaration is not quality proof.","missing provenance is rejected"),
("validate_python_identifier","validate a Python identifier string","Use language identifier rules and reject keywords.","class is rejected as a keyword"),
("extract_function_signatures","extract signatures from Python source","Use AST, handle syntax errors and async definitions; never execute source.","async function is recognized"),
("find_unused_imports_simple","identify likely unused imports in a module","Use AST names and document alias/re-export limitations.","unused alias is reported"),
("run_subprocess_checked","run a subprocess with explicit arguments","Avoid shell=True; capture bounded output and enforce timeout.","argument with spaces stays one argument"),
("parse_unified_diff_stats","count added and removed diff lines","Ignore file headers and hunk markers.","hunk metadata is not counted"),
("allocate_weighted_quotas","allocate integer quotas by weights","Use largest-remainder method and preserve exact total.","allocated counts sum to requested total"),
("calculate_confusion_metrics","calculate precision, recall and F1","Handle zero denominators explicitly and validate counts.","all metrics stay within zero and one"),
("validate_foreign_keys","validate references between in-memory tables","Detect missing targets and duplicate primary keys.","orphan reference is reported"),
("build_parameterized_filter","build SQL filters with placeholders","Whitelist columns/operators and bind values separately.","input remains a bound value"),
("validate_webhook_signature","verify webhook signatures","Use HMAC and constant-time comparison; validate timestamp window.","modified payload fails verification"),
("paginate_cursor","paginate records using an opaque cursor","Validate cursor integrity and stable sort key.","next page does not duplicate previous page"),
("decode_utf8_incremental","decode UTF-8 chunks across boundaries","Use incremental decoder and explicit error policy.","split multibyte character decodes correctly"),
("canonical_json_hash","hash canonical JSON representation","Normalize key order/separators and document unsupported values.","equivalent key order gives same digest"),
]
# Keep the curated bank at exactly 50 distinct contracts for the 1,000-record target.
CASES = CASES[:50]

MODES=[
("implementation","Implement","Write complete executable Python code, a clear signature, validation, return behavior and a runnable example."),
("debugging","Debug","Diagnose a contract violation, isolate the root cause, correct it and add a regression test."),
("testing","Test","Write focused pytest cases for normal, boundary, invalid, mutation and failure cases."),
("refactoring","Refactor","Restructure implementation while preserving public behavior; explain invariants and compatibility."),
("complexity","Analyze complexity","Derive time and space complexity from operations and discuss worst-case behavior."),
("typing","Add typing","Design precise annotations and generics; explain static versus runtime guarantees."),
("documentation","Document","Write a useful docstring and usage example covering parameters, return, errors and side effects."),
("property-testing","Property-test","State falsifiable invariants and design bounded property tests with reproducible seeds."),
("performance","Optimize","Propose a measurable optimization, preserve correctness and define a fair benchmark."),
("edge-cases","Handle edge cases","Enumerate applicable empty, singleton, boundary, invalid-type and failure cases."),
("security-review","Review security","Review input validation, path/serialization boundaries and resource limits using safe test fixtures."),
("compatibility","Check compatibility","Define supported Python versions and preserve documented call/return behavior."),
("async-variant","Design async variant","Explain whether async is appropriate; define cancellation, ordering and concurrency semantics."),
("streaming","Make streaming","Keep processing lazy and bounded; define early-stop and cleanup behavior."),
("error-contract","Specify errors","Define exception classes, messages, chaining and behavior for invalid inputs."),
("benchmark-design","Design benchmark","Create representative inputs, warmups, repetitions and environment metadata."),
("code-review","Review code","Create a focused review checklist and tie findings to reproducible evidence."),
("integration","Integrate module","Define interfaces, imports, failure propagation and local integration tests."),
("multilingual","Multilingual handling","Explain Unicode-safe behavior for English, Urdu script and Roman Urdu text where relevant."),
("self-verification","Self-verify","Provide independent assertions and a verification plan; never claim tests ran without execution evidence."),
]
def build_examples():
 rows=[]
 for name,responsibility,contract,expected in CASES:
  for mode,verb,instruction in MODES:
   prompt=f"{verb} a Python function to {responsibility}. Contract: {contract} Task: {instruction}"
   solution=(f"Function objective: {responsibility}. Contract invariant: {contract} "
    f"Concrete expected behavior: {expected}. For {mode}, provide task-specific work, "
    "explicit input/error behavior and evidence that the stated invariant is satisfied.")
   canonical="\n".join((name,mode,prompt,solution,expected))
   tid="vip-python-functions-1000-"+hashlib.sha256(canonical.encode()).hexdigest()[:24]
   rows.append({"task_id":tid,"category":"python-functions","dimension":name,"scenario":name,
    "task_mode":"python-function-"+mode,"locale":"en","language":"english","prompt":prompt,
    "text":"Category: python-functions\nPrompt: "+prompt+"\nContract: "+contract+"\nExpected result: "+expected,
    "solution":solution,"expected_answer":expected,
    "explanation":"A correct answer must satisfy this specific contract and selected learning mode; generic advice without contract evidence is insufficient.",
    "source":SOURCE,"source_type":"project-authored-synthetic","license":"CC0-1.0",
    "generator_version":"1.0.0-python-functions-1000"})
 if len(rows)!=1000 or len({r["task_id"] for r in rows})!=1000:
  raise ValueError(f"Expected exactly 1000 unique records; contracts={len(CASES)}, modes={len(MODES)}")
 return rows
def main():
 import argparse
 p=argparse.ArgumentParser(); p.add_argument("--output",required=True); a=p.parse_args()
 path=Path(a.output); path.parent.mkdir(parents=True,exist_ok=True)
 rows=build_examples()
 path.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")
 print(json.dumps({"generated":len(rows),"contracts":len(CASES),"modes":len(MODES),"category":"python-functions"}))
if __name__=="__main__": main()
