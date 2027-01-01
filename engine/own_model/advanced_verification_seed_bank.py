"""Project-authored advanced verification examples; deterministic and offline only."""
from __future__ import annotations
import ast
import hashlib
import json
from pathlib import Path

SOURCE = "MY OWN VIP AI CODE STUDIO hand-authored advanced verification bank"
LICENSE = "CC0-1.0"

BANK = {
    "mutation-testing": [
        ("Detect a boundary mutant that changes an inclusive limit to an exclusive limit.",
         "def within_limit(value, limit):\n    return value <= limit\n\ndef test_within_limit(fn):\n    return fn(5, 5) is True and fn(6, 5) is False\n\ndef mutant(value, limit):\n    return value < limit\n\nprint({'original': test_within_limit(within_limit), 'mutant_killed': not test_within_limit(mutant)})",
         "{'original': True, 'mutant_killed': True}"),
        ("Use a mutation score while treating equivalent mutants as excluded.",
         "def mutation_score(killed, non_equivalent):\n    if non_equivalent <= 0 or killed < 0 or killed > non_equivalent:\n        raise ValueError('invalid mutation counts')\n    return round(100 * killed / non_equivalent, 1)\n\nprint(mutation_score(8, 10))",
         "80.0"),
        ("Design a test that kills a mutant which drops duplicate items.",
         "def preserve_duplicates(values):\n    return list(values)\n\ndef mutant(values):\n    return list(dict.fromkeys(values))\n\ndef test_preserve_duplicates(fn):\n    return fn(['a', 'a', 'b']) == ['a', 'a', 'b']\n\nprint(test_preserve_duplicates(preserve_duplicates), not test_preserve_duplicates(mutant))",
         "True True"),
        ("Distinguish a surviving mutant from a test failure.",
         "def classify_mutant(test_passed, original_passed):\n    if not original_passed:\n        return 'baseline-failed'\n    return 'survived' if test_passed else 'killed'\n\nprint(classify_mutant(True, True), classify_mutant(False, True))",
         "survived killed"),
        ("Check that a mutation campaign reports denominator and exclusions.",
         "def campaign_report(killed, survived, equivalent):\n    total = killed + survived\n    return {'examined': total + equivalent, 'score': round(100*killed/total, 1) if total else None, 'equivalent_excluded': equivalent}\n\nprint(campaign_report(6, 2, 1))",
         "{'examined': 9, 'score': 75.0, 'equivalent_excluded': 1}"),
    ],
    "fault-injection": [
        ("Inject a one-time dependency failure and verify bounded retry succeeds.",
         "class FlakyStore:\n    def __init__(self): self.calls = 0\n    def read(self):\n        self.calls += 1\n        if self.calls == 1: raise OSError('simulated transient failure')\n        return 'ready'\n\ndef read_with_one_retry(store):\n    try: return store.read()\n    except OSError: return store.read()\n\nstore = FlakyStore()\nprint(read_with_one_retry(store), store.calls)",
         "ready 2"),
        ("Verify fallback behavior when an optional cache is unavailable.",
         "def load_value(cache, source):\n    try: return cache.get('item')\n    except OSError: return source()\n\nclass BrokenCache:\n    def get(self, key): raise OSError('simulated cache outage')\n\nprint(load_value(BrokenCache(), lambda: 'source-value'))",
         "source-value"),
        ("Inject malformed input and confirm validation fails closed.",
         "def parse_count(raw):\n    if not isinstance(raw, str) or not raw.isdecimal():\n        raise ValueError('invalid count')\n    return int(raw)\n\ntry: parse_count('12x')\nexcept ValueError: print('rejected safely')",
         "rejected safely"),
        ("Simulate a timeout result without sleeping or contacting a service.",
         "def fetch_with_timeout(fetch):\n    try: return fetch()\n    except TimeoutError: return {'status': 'unavailable', 'retryable': True}\n\nprint(fetch_with_timeout(lambda: (_ for _ in ()).throw(TimeoutError())))",
         "{'status': 'unavailable', 'retryable': True}"),
        ("Ensure a failed transaction leaves the in-memory state unchanged.",
         "def apply_transaction(state, operation):\n    candidate = dict(state)\n    operation(candidate)\n    state.clear(); state.update(candidate)\n    return state\n\nstate = {'balance': 10}\ndef fail(candidate):\n    candidate['balance'] = -5\n    raise RuntimeError('injected failure')\ntry: apply_transaction(state, fail)\nexcept RuntimeError: pass\nprint(state)",
         "{'balance': 10}"),
    ],
    "self-verification": [
        ("Independently verify a generated list using count, uniqueness, and ordering invariants.",
         "def verify_ids(values):\n    return len(values) == 3 and len(set(values)) == 3 and values == sorted(values)\n\nresult = [2, 4, 7]\nprint({'result': result, 'verified': verify_ids(result)})",
         "{'result': [2, 4, 7], 'verified': True}"),
        ("Recompute a total independently and detect a reported-total mismatch.",
         "def verify_total(values, reported):\n    independently_computed = sum(values)\n    return {'reported': reported, 'computed': independently_computed, 'valid': reported == independently_computed}\n\nprint(verify_total([3, 5, 2], 11))",
         "{'reported': 11, 'computed': 10, 'valid': False}"),
        ("Validate a structured response against required fields and types.",
         "def verify_response(payload):\n    return (isinstance(payload, dict) and isinstance(payload.get('ok'), bool)\n            and isinstance(payload.get('items'), list) and isinstance(payload.get('count'), int)\n            and payload['count'] == len(payload['items']))\n\nprint(verify_response({'ok': True, 'items': ['a', 'b'], 'count': 2}))",
         "True"),
        ("Use a second implementation to cross-check a simple calculation.",
         "def sum_loop(values):\n    total = 0\n    for value in values: total += value\n    return total\n\ndef verify_sum(values):\n    primary = sum_loop(values)\n    independent = sum(values)\n    return primary == independent\n\nprint(verify_sum([4, -1, 8]))",
         "True"),
        ("Report uncertainty rather than claiming verification when evidence is missing.",
         "def verification_status(test_result, evidence_present):\n    if not evidence_present: return 'NOT_VERIFIED'\n    return 'PASS' if test_result else 'FAIL'\n\nprint(verification_status(True, False), verification_status(False, True))",
         "NOT_VERIFIED FAIL"),
    ],
}

def build_seed_bank() -> list[dict]:
    rows = []
    for category, cases in BANK.items():
        for task, solution, expected in cases:
            ast.parse(solution)
            canonical = "\n".join((category, task, solution, expected))
            task_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            prompt = f"Skill: {category}. Scenario: {task}"
            rows.append({
                "task_id": task_id, "prompt": prompt,
                "text": f"Category: {category}\nPrompt: {prompt}\nReference solution:\n{solution}\nExpected result: {expected}",
                "solution": solution, "solution_language": "python",
                "expected_answer": expected, "category": category,
                "locale": "en", "language": "en", "source": SOURCE,
                "license": LICENSE, "source_type": "project-authored-synthetic",
                "generator_version": "1.0.0-advanced-verification",
            })
    if len({row["task_id"] for row in rows}) != len(rows):
        raise ValueError("Duplicate advanced verification task IDs")
    return rows

def main() -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = build_seed_bank()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    print(json.dumps({"records": len(rows), "skills": len(BANK), "per_skill": 5, "external_sources": 0}, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
