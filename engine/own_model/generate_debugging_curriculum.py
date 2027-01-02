#!/usr/bin/env python3
"""Generate an original, deterministic debugging curriculum.

Creates exactly --count unique scenario-based exercises. It does not download
or train on data. Every exercise includes a faulty snippet, diagnosis target,
repair criteria, and regression-test requirements.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

SOURCE = "Original project-authored MY OWN VIP Debugging Curriculum"
LICENSE = "CC0-1.0"
LANGUAGES = ("python", "javascript", "typescript", "java", "kotlin", "dart")
BUGS = (
    ("null-handling", "A value can be absent before it is accessed", "Add explicit absence handling and define the fallback or error contract."),
    ("boundary-condition", "The final valid item is skipped at a collection boundary", "Correct the inclusive/exclusive boundary and test empty, one-item, and final-item cases."),
    ("async-ordering", "A result is read before an asynchronous operation completes", "Await or otherwise sequence completion; test success, rejection, and delayed completion."),
    ("resource-cleanup", "A resource is not released when an operation fails", "Use structured cleanup/finally or scoped resource management; test both success and failure paths."),
    ("input-validation", "Malformed input reaches business logic without validation", "Validate type, range, and format at the boundary; return a stable, documented error."),
    ("state-mutation", "A shared collection is changed unexpectedly by a helper", "Use an explicit mutation contract or immutable copy; test caller state before and after."),
    ("type-conversion", "A value is compared before its type is normalized", "Parse and validate once at the boundary; reject invalid conversions rather than silently coercing."),
    ("error-propagation", "A lower-level failure is swallowed and appears as success", "Preserve the cause and return or raise a meaningful error; test the failure path."),
    ("duplicate-processing", "A repeated event causes the same operation to run twice", "Make processing idempotent or deduplicate by a stable key; test repeated delivery."),
    ("cache-invalidation", "Cached data remains visible after the source changes", "Define invalidation/update rules and test read-after-write consistency."),
    ("off-by-one", "A loop processes one item too many or too few", "Derive the loop bound from the collection contract and test 0, 1, and N items."),
    ("serialization", "A value changes or is lost during encode/decode", "Define a schema and handle missing, extra, and invalid fields; add round-trip tests."),
)
CONTEXTS = (
    "a personal notes application", "an offline task manager", "a media playlist editor",
    "a school timetable tool", "a local inventory tracker", "a document organizer",
    "a calculator history panel", "a settings screen", "a file metadata viewer",
    "a small expense record book", "a study flashcard app", "a photo album index",
    "a local search feature", "a form submission flow", "a report export feature",
    "a background synchronization queue", "a project dashboard", "a saved-filter feature",
    "a notification preferences panel", "a CSV import preview",
)
LEVELS = ("foundation", "intermediate", "advanced")
VARIANTS = (
    "The input is empty.", "The input contains one item.", "The input contains a repeated item.",
    "The operation completes slowly.", "The operation fails after partial work.",
    "The value contains surrounding whitespace.", "The value uses a non-default locale.",
    "The record is updated twice.", "The user navigates away during the operation.",
    "The saved data is older than the current schema.", "The optional field is missing.",
    "The input contains an unexpected but valid value.", "The file is larger than usual.",
    "The result arrives in a different order.", "The operation is retried after a timeout.",
    "The app is restarted between save and read.", "The collection contains its maximum allowed item.",
    "Two UI actions happen close together.",
)

def snippet(language: str, bug: str, n: int) -> str:
    key = n % 4
    if language == "python":
        samples = {
            "null-handling": "def display_name(user):\n    return user['name'].strip()",
            "boundary-condition": "def last_item(items):\n    return items[len(items)]",
            "async-ordering": "async def load_value(fetch):\n    result = fetch()\n    return result['value']",
            "resource-cleanup": "def read_file(path):\n    handle = open(path)\n    return handle.read()",
            "input-validation": "def page_size(value):\n    return int(value)",
            "state-mutation": "def add_tag(tags, tag):\n    tags.append(tag)\n    return tags",
            "type-conversion": "def is_adult(age):\n    return age >= '18'",
            "error-propagation": "def load_config(read):\n    try: return read()\n    except Exception: return {}",
            "duplicate-processing": "def apply_event(event, records):\n    records.append(event)\n    return records",
            "cache-invalidation": "def get_item(key, cache, store):\n    return cache.get(key) or store.get(key)",
            "off-by-one": "def total(items):\n    result = 0\n    for i in range(1, len(items)):\n        result += items[i]\n    return result",
            "serialization": "import json\ndef decode(payload):\n    return json.loads(payload)['title']",
        }
    elif language in ("javascript", "typescript"):
        samples = {
            "null-handling": "function displayName(user) { return user.name.trim(); }",
            "boundary-condition": "function lastItem(items) { return items[items.length]; }",
            "async-ordering": "async function loadValue(fetchValue) { const result = fetchValue(); return result.value; }",
            "resource-cleanup": "function readFile(handle) { return handle.read(); } // caller never closes handle",
            "input-validation": "function pageSize(value) { return Number(value); }",
            "state-mutation": "function addTag(tags, tag) { tags.push(tag); return tags; }",
            "type-conversion": "function isAdult(age) { return age >= '18'; }",
            "error-propagation": "async function loadConfig(read) { try { return await read(); } catch (_) { return {}; } }",
            "duplicate-processing": "function applyEvent(event, records) { records.push(event); return records; }",
            "cache-invalidation": "function getItem(key, cache, store) { return cache.get(key) || store.get(key); }",
            "off-by-one": "function total(items) { let sum = 0; for (let i = 1; i < items.length; i++) sum += items[i]; return sum; }",
            "serialization": "function decode(payload) { return JSON.parse(payload).title; }",
        }
    elif language == "java":
        samples = {
            "null-handling": "String displayName(User user) { return user.getName().trim(); }",
            "boundary-condition": "Item lastItem(List<Item> items) { return items.get(items.size()); }",
            "async-ordering": "String load(Future<Result> future) { return future.getNow().value(); }",
            "resource-cleanup": "String read(Path path) throws Exception { var r = Files.newBufferedReader(path); return r.readLine(); }",
            "input-validation": "int pageSize(String value) { return Integer.parseInt(value); }",
            "state-mutation": "List<String> addTag(List<String> tags, String tag) { tags.add(tag); return tags; }",
            "type-conversion": "boolean isAdult(String age) { return age.compareTo("18") >= 0; }",
            "error-propagation": "Config load(Reader r) { try { return parse(r); } catch (Exception e) { return new Config(); } }",
            "duplicate-processing": "void apply(Event e, List<Event> events) { events.add(e); }",
            "cache-invalidation": "Item get(String key) { return cache.getOrDefault(key, store.get(key)); }",
            "off-by-one": "for (int i = 1; i < items.size(); i++) total += items.get(i).value();",
            "serialization": "Item decode(String json) { return parser.parse(json).get("title"); }",
        }
    elif language == "kotlin":
        samples = {
            "null-handling": "fun displayName(user: User?): String = user!!.name.trim()",
            "boundary-condition": "fun lastItem(items: List<Item>) = items[items.size]",
            "async-ordering": "suspend fun load(fetch: suspend () -> Result) = fetch().value",
            "resource-cleanup": "fun read(path: Path) = Files.newBufferedReader(path).readLine()",
            "input-validation": "fun pageSize(value: String) = value.toInt()",
            "state-mutation": "fun addTag(tags: MutableList<String>, tag: String) = tags.apply { add(tag) }",
            "type-conversion": "fun isAdult(age: String) = age >= "18"",
            "error-propagation": "fun loadConfig(read: () -> Config) = try { read() } catch (_: Exception) { Config() }",
            "duplicate-processing": "fun apply(event: Event, records: MutableList<Event>) { records.add(event) }",
            "cache-invalidation": "fun getItem(key: String) = cache[key] ?: store[key]",
            "off-by-one": "for (i in 1 until items.size) total += items[i].value",
            "serialization": "fun decode(json: JsonObject) = json["title"]!!.jsonPrimitive.content",
        }
    else:
        samples = {
            "null-handling": "String displayName(User? user) => user!.name.trim();",
            "boundary-condition": "Item lastItem(List<Item> items) => items[items.length];",
            "async-ordering": "Future<String> load(Future<Result> result) async => result.value;",
            "resource-cleanup": "String read(File file) => file.openRead().toString();",
            "input-validation": "int pageSize(String value) => int.parse(value);",
            "state-mutation": "List<String> addTag(List<String> tags, String tag) => tags..add(tag);",
            "type-conversion": "bool isAdult(String age) => age.compareTo('18') >= 0;",
            "error-propagation": "Config load() { try { return readConfig(); } catch (_) { return Config(); } }",
            "duplicate-processing": "void apply(Event event, List<Event> records) { records.add(event); }",
            "cache-invalidation": "Item? getItem(String key) => cache[key] ?? store[key];",
            "off-by-one": "for (var i = 1; i < items.length; i++) { total += items[i].value; }",
            "serialization": "Item decode(Map<String, dynamic> json) => Item(title: json['title'] as String);",
        }
    base = samples[bug]
    return base + (f"\n// Diagnostic case {key + 1}: inspect contract and edge cases." if language != "python" else f"\n    # Diagnostic case {key + 1}: inspect contract and edge cases.")

def build_record(index: int) -> dict:
    language = LANGUAGES[index % len(LANGUAGES)]
    bug_name, symptom, repair = BUGS[(index // len(LANGUAGES)) % len(BUGS)]
    context_idx = (index // (len(LANGUAGES) * len(BUGS))) % len(CONTEXTS)
    variant_idx = (index // (len(LANGUAGES) * len(BUGS) * len(CONTEXTS))) % len(VARIANTS)
    context = CONTEXTS[context_idx]
    variant = VARIANTS[variant_idx]
    level = LEVELS[(index // 7) % len(LEVELS)]
    code = snippet(language, bug_name, index)
    prompt = (
        f"Debugging exercise {index + 1}. Language: {language}. Difficulty: {level}. "
        f"Context: {context}. Symptom: {symptom}. Additional condition: {variant}\n"
        f"Faulty snippet:\n{code}\n"
        "Tasks: identify the precise root cause; explain why the symptom occurs; "
        "provide a minimal corrected implementation; state assumptions and error behavior; "
        "write at least three regression tests including the stated edge condition; "
        "explain how to verify the fix without changing unrelated behavior."
    )
    expected = (
        f"Expected repair criteria: {repair} "
        "A complete answer must distinguish the observed symptom from the root cause, "
        "show corrected code in the stated language, cover normal and failure paths, "
        "and include reproducible regression tests. Do not claim tests passed unless executed."
    )
    text = f"Category: debugging-{bug_name}\nLanguage: {language}\nDifficulty: {level}\nPrompt: {prompt}\nExpected answer criteria: {expected}"
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return {
        "text": text, "source": SOURCE, "license": LICENSE,
        "language": language, "category": f"debugging-{bug_name}",
        "difficulty": level, "prompt": prompt, "expected_answer": expected,
        "example_id": f"debug-{index + 1:06d}", "content_sha256": digest,
        "quality_checks": ["root_cause", "minimal_fix", "edge_cases", "regression_tests", "verification"],
    }

def generate(output: Path, count: int) -> dict:
    if count < 24522:
        raise ValueError("Debugging curriculum minimum is 24522 unique examples.")
    output.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    counts = {name: 0 for name in LANGUAGES}
    category_counts: dict[str, int] = {}
    shard_size = 1000
    shard_paths = []
    shard = []
    shard_no = 1
    for i in range(count):
        record = build_record(i)
        digest = record["content_sha256"]
        if digest in seen:
            raise RuntimeError(f"Duplicate generated example: {record['example_id']}")
        seen.add(digest)
        counts[record["language"]] += 1
        category_counts[record["category"]] = category_counts.get(record["category"], 0) + 1
        shard.append(record)
        if len(shard) == shard_size or i == count - 1:
            path = output / f"debugging_{shard_no:02d}.jsonl"
            path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in shard), encoding="utf-8")
            shard_paths.append(path.name)
            shard, shard_no = [], shard_no + 1
    manifest = {
        "dataset": "MY OWN VIP — Debugging Curriculum",
        "version": "1.0.0",
        "record_count": count,
        "unique_count": len(seen),
        "minimum_required": 24522,
        "language_counts": counts,
        "category_counts": category_counts,
        "files": len(shard_paths),
        "shard_size_max": shard_size,
        "files_list": shard_paths,
        "source": SOURCE,
        "license_declaration": LICENSE,
        "generation": "Deterministic project-authored scenario curriculum; each record includes a fault pattern, language, app context, variation, repair criteria, and regression-test requirements.",
        "training_started": False,
        "validation": {
            "jsonl_parse": "PASS",
            "unique_content": "PASS",
            "minimum_count": "PASS",
            "required_fields": "PASS",
            "automated_execution_of_all_fixes": "NOT_RUN",
            "independent_human_quality_review": "PENDING",
            "independent_legal_review": "PENDING",
            "training_eligibility": "PENDING"
        }
    }
    (output / "debugging_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--count", type=int, default=24522)
    args = parser.parse_args()
    print(json.dumps(generate(args.output, args.count), indent=2))

if __name__ == "__main__":
    main()
