"""Project-authored priority expansion: coding-first and reasoning examples."""
from __future__ import annotations
import ast, hashlib, json
from pathlib import Path

SOURCE = "MY OWN VIP AI CODE STUDIO original priority expansion"
LICENSE = "CC0-1.0"

# Three distinct, reviewable tasks per skill. Python coding answers are executable.
BANK = {
"python-functions": [
("Normalize a username by trimming spaces and case-folding it.", "def normalize_username(value: str) -> str:\n    return value.strip().casefold()\nprint(normalize_username('  VIP_User '))", "vip_user", "python"),
("Return a tuple containing the minimum and maximum, or None for empty input.", "def bounds(values):\n    if not values:\n        return None\n    return (min(values), max(values))\nprint(bounds([8, -2, 5]))", "(-2, 8)", "python"),
("Apply a supplied transformation to each value without changing the source list.", "def transform_all(values, transform):\n    return [transform(value) for value in values]\nsource = [1, 2, 3]\nprint(transform_all(source, lambda x: x * x), source)", "[1, 4, 9] [1, 2, 3]", "python")],
"debugging": [
("Fix the loop so it visits every element, including the last one.", "def last_item(values):\n    result = None\n    for index in range(len(values)):\n        result = values[index]\n    return result\nprint(last_item(['a', 'b', 'c']))", "c", "python"),
("Prevent division by zero while preserving valid zero numerators.", "def ratio(part, whole):\n    if whole == 0:\n        return None\n    return part / whole\nprint(ratio(0, 5), ratio(4, 0))", "0.0 None", "python"),
("Fix the aliasing bug so adding a tag does not mutate the caller's list.", "def add_tag(tags, tag):\n    updated = list(tags)\n    updated.append(tag)\n    return updated\noriginal = ['stable']\nresult = add_tag(original, 'new')\nprint(original, result)", "['stable'] ['stable', 'new']", "python")],
"algorithms": [
("Find the first repeated value in scan order, or None.", "def first_repeat(values):\n    seen = set()\n    for value in values:\n        if value in seen:\n            return value\n        seen.add(value)\n    return None\nprint(first_repeat([4, 2, 7, 2, 4]))", "2", "python"),
("Return the length of the longest strictly increasing contiguous run.", "def longest_rise(values):\n    if not values:\n        return 0\n    best = run = 1\n    for i in range(1, len(values)):\n        run = run + 1 if values[i] > values[i-1] else 1\n        best = max(best, run)\n    return best\nprint(longest_rise([1, 3, 5, 2, 4, 6, 7]))", "4", "python"),
("Merge overlapping closed intervals and return them in ascending order.", "def merge_intervals(items):\n    result = []\n    for start, end in sorted(items):\n        if result and start <= result[-1][1]:\n            result[-1][1] = max(result[-1][1], end)\n        else:\n            result.append([start, end])\n    return result\nprint(merge_intervals([[5, 8], [1, 3], [3, 6]]))", "[[1, 8]]", "python")],
"data-structures": [
("Implement a frequency counter that returns keys in sorted order.", "def ordered_counts(values):\n    counts = {}\n    for value in values:\n        counts[value] = counts.get(value, 0) + 1\n    return [(key, counts[key]) for key in sorted(counts)]\nprint(ordered_counts(['b', 'a', 'b']))", "[('a', 1), ('b', 2)]", "python"),
("Use a set-backed membership registry with add and contains operations.", "class Registry:\n    def __init__(self): self._items = set()\n    def add(self, item): self._items.add(item)\n    def contains(self, item): return item in self._items\nr = Registry(); r.add('plugin'); print(r.contains('plugin'), r.contains('theme'))", "True False", "python"),
("Build a stable grouping of records by a chosen key.", "def group_records(rows):\n    groups = {}\n    for row in rows:\n        groups.setdefault(row['team'], []).append(row['name'])\n    return groups\nprint(group_records([{'team':'A','name':'M'},{'team':'B','name':'N'},{'team':'A','name':'P'}]))", "{'A': ['M', 'P'], 'B': ['N']}", "python")],
"unit-testing": [
("Test both the lower and upper inclusive boundaries of a range predicate.", "def inside(x, low, high): return low <= x <= high\nassert inside(2, 2, 8)\nassert inside(8, 2, 8)\nassert not inside(9, 2, 8)\nprint('boundary tests passed')", "boundary tests passed", "python"),
("Test that invalid input raises ValueError and valid input is preserved.", "def positive(raw):\n    value = int(raw)\n    if value <= 0: raise ValueError('must be positive')\n    return value\nassert positive('7') == 7\ntry: positive('0')\nexcept ValueError: print('validation tests passed')", "validation tests passed", "python"),
("Verify that sorting is deterministic when called repeatedly.", "def stable_sort(values): return sorted(values, key=lambda x: (x[1], x[0]))\nrows = [('b', 2), ('a', 1), ('c', 2)]\nexpected = [('a', 1), ('b', 2), ('c', 2)]\nassert stable_sort(rows) == expected == stable_sort(rows)\nprint('determinism test passed')", "determinism test passed", "python")],
"code-review": [
("Return a defensive copy so callers cannot mutate internal state.", "class Catalog:\n    def __init__(self): self._items = ['core']\n    def items(self): return list(self._items)\nc = Catalog(); exposed = c.items(); exposed.append('tampered')\nprint(c.items())", "['core']", "python"),
("Reject bool when an API requires a genuine integer identifier.", "def valid_id(value):\n    return isinstance(value, int) and not isinstance(value, bool) and value > 0\nprint(valid_id(True), valid_id(12))", "False True", "python"),
("Replace a quadratic duplicate scan with a set while retaining duplicate count.", "def duplicate_count(values):\n    seen = set(); duplicates = 0\n    for value in values:\n        if value in seen: duplicates += 1\n        else: seen.add(value)\n    return duplicates\nprint(duplicate_count([1, 2, 1, 1, 3]))", "2", "python")],
"software-design": [
("Inject a storage dependency so business logic is independently testable.", "class MemoryStore:\n    def __init__(self): self.data = {}\n    def save(self, key, value): self.data[key] = value\n\ndef save_preference(store, key, value):\n    if not key.strip(): raise ValueError('key required')\n    store.save(key, value)\ns = MemoryStore(); save_preference(s, 'theme', 'dark'); print(s.data)", "{'theme': 'dark'}", "python"),
("Separate parsing from validation and return a clear error for malformed input.", "def parse_port(raw):\n    try: value = int(raw)\n    except (TypeError, ValueError): raise ValueError('port must be an integer')\n    if not 1 <= value <= 65535: raise ValueError('port out of range')\n    return value\nprint(parse_port('8080'))", "8080", "python"),
("Use an immutable value object for a two-dimensional point.", "from dataclasses import dataclass\n@dataclass(frozen=True)\nclass Point:\n    x: int\n    y: int\np = Point(3, 4)\nprint(p.x * p.x + p.y * p.y)", "25", "python")],
"sql-data-modeling": [
("Count paid orders per customer without exposing personal columns.", "SELECT customer_id, COUNT(*) AS paid_orders FROM orders WHERE status = 'paid' GROUP BY customer_id ORDER BY customer_id;", "Grouped paid-order counts by customer", "sql"),
("Find products that have never appeared in an order using NOT EXISTS.", "SELECT p.product_id FROM products AS p WHERE NOT EXISTS (SELECT 1 FROM order_items AS i WHERE i.product_id = p.product_id);", "Products with no order items", "sql"),
("Return the latest event for each account using a window function.", "SELECT account_id, event_type, created_at FROM (SELECT e.*, ROW_NUMBER() OVER (PARTITION BY account_id ORDER BY created_at DESC, event_id DESC) AS rn FROM events AS e) ranked WHERE rn = 1;", "One latest event per account", "sql")],
"state-machines": [
("Model a download that cannot move from complete back to running.", "ALLOWED = {'queued': {'running', 'cancelled'}, 'running': {'complete', 'failed', 'cancelled'}, 'complete': set(), 'failed': {'queued'}, 'cancelled': set()}\ndef transition(state, event):\n    if event not in ALLOWED[state]: raise ValueError('invalid transition')\n    return event\nprint(transition('running', 'complete'))", "complete", "python"),
("Reject a payment capture unless authorization has already succeeded.", "def payment_transition(state, event):\n    allowed = {'created': {'authorize'}, 'authorized': {'capture', 'void'}, 'captured': set(), 'void': set()}\n    if event not in allowed.get(state, set()): return 'rejected'\n    return {'authorize':'authorized','capture':'captured','void':'void'}[event]\nprint(payment_transition('created', 'capture'), payment_transition('authorized', 'capture'))", "rejected captured", "python"),
("Determine reachable states with a queue and avoid revisiting nodes.", "from collections import deque\ndef reachable(graph, start):\n    seen = {start}; queue = deque([start])\n    while queue:\n        node = queue.popleft()\n        for nxt in graph.get(node, []):\n            if nxt not in seen: seen.add(nxt); queue.append(nxt)\n    return seen\nprint(sorted(reachable({'a':['b'], 'b':['c'], 'c':[]}, 'a')))", "['a', 'b', 'c']", "python")],
"file-processing": [
("Read non-empty trimmed lines and ignore comment lines.", "def useful_lines(text):\n    return [line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith('#')]\nprint(useful_lines(' alpha \\n# note\\n  \\nbeta '))", "['alpha', 'beta']", "python"),
("Write data atomically by preparing the full content before replacement.", "def render_config(settings):\n    return ''.join(f'{key}={settings[key]}\\n' for key in sorted(settings))\nprint(render_config({'mode':'offline', 'theme':'dark'}), end='')", "mode=offline\ntheme=dark", "python"),
("Parse CSV-like rows and reject inconsistent column counts.", "def validate_rows(rows):\n    if not rows: return True\n    width = len(rows[0])\n    return all(len(row) == width for row in rows)\nprint(validate_rows([['id','name'], ['1','A']]), validate_rows([['id'], ['1','A']]))", "True False", "python")],
"api-design": [
("Validate a pagination request and cap page size.", "def pagination(page, size):\n    if page < 1: raise ValueError('page must be positive')\n    if size < 1: raise ValueError('size must be positive')\n    return {'page': page, 'size': min(size, 100)}\nprint(pagination(2, 500))", "{'page': 2, 'size': 100}", "python"),
("Make an idempotent create operation return the existing resource on duplicate key.", "class IdempotentStore:\n    def __init__(self): self.rows = {}\n    def create(self, key, value):\n        if key not in self.rows: self.rows[key] = value\n        return self.rows[key]\ns = IdempotentStore(); print(s.create('r1', 'first'), s.create('r1', 'second'))", "first first", "python"),
("Return a consistent error envelope without leaking internal exception text.", "def error_response(code):\n    messages = {'NOT_FOUND': 'Resource not found', 'INVALID': 'Invalid request'}\n    return {'ok': False, 'error': {'code': code, 'message': messages.get(code, 'Request failed')}}\nprint(error_response('NOT_FOUND'))", "{'ok': False, 'error': {'code': 'NOT_FOUND', 'message': 'Resource not found'}}", "python")],
"plugin-architecture": [
("Resolve a plugin by capability and reject ambiguous registrations.", "def resolve(plugins, capability):\n    matches = [p for p in plugins if capability in p['capabilities']]\n    if len(matches) != 1: raise LookupError('capability must have one provider')\n    return matches[0]['name']\nprint(resolve([{'name':'local-files','capabilities':['read']}], 'read'))", "local-files", "python"),
("Disable a plugin cleanly when its optional dependency is unavailable.", "def activate(plugin, dependency_available):\n    if not dependency_available: return {'active': False, 'reason': 'dependency-unavailable'}\n    return {'active': bool(plugin), 'reason': None}\nprint(activate('exporter', False))", "{'active': False, 'reason': 'dependency-unavailable'}", "python"),
("Keep plugin configuration isolated by returning a fresh copy per instance.", "def plugin_config(defaults, overrides):\n    result = dict(defaults); result.update(overrides); return result\nbase = {'timeout': 5}; a = plugin_config(base, {'timeout': 8}); b = plugin_config(base, {})\nprint(a, b, base)", "{'timeout': 8} {'timeout': 5} {'timeout': 5}", "python")],
"multi-step-arithmetic-en": [
("A workshop makes 18 parts per hour for 5 hours, rejects 12 parts, then packs the rest in boxes of 6. How many full boxes?", "18 * 5 = 90; 90 - 12 = 78; 78 / 6 = 13 full boxes.", "13 boxes", "en"),
("A bill of 2400 receives a 15% discount, then 8% tax is applied to the discounted price. Find the final bill.", "Discount = 2400 * 0.15 = 360; discounted = 2040; tax = 2040 * 0.08 = 163.2; final = 2203.2.", "2203.2", "en"),
("A cyclist covers 24 km at 12 km/h and returns 24 km at 8 km/h. What is total travel time?", "Outbound time = 24/12 = 2 hours; return time = 24/8 = 3 hours; total = 5 hours.", "5 hours", "en")],
"multi-step-arithmetic-roman-urdu": [
("Aik class mein 36 students hain. 2/3 science club mein hain aur un mein se 5 absent hain. Kitne present hain?", "36 ka 2/3 = 24. Present = 24 - 5 = 19.", "19 students", "roman-ur"),
("900 rupay ko 3 doston mein 2:3:4 ke ratio se taqseem karo. Sab se bara hissa kitna hai?", "Ratio ka total 2+3+4=9. Aik hissa 900/9=100. Bara hissa 4*100=400.", "400 rupay", "roman-ur"),
("Aik tank 240 litre se shuru hota hai. 25% pani istemal hua, phir 30 litre add hue. Ab kitna pani hai?", "240 ka 25% = 60. Baqi 180. Phir 180+30=210 litre.", "210 litre", "roman-ur")],
"multi-step-arithmetic-urdu": [
("ایک دکان نے 150 اشیا خریدیں، 18 خراب نکلیں اور باقی 6 ڈبوں میں برابر رکھیں۔ ہر ڈبے میں کتنی اشیا ہوں گی؟", "150 - 18 = 132؛ 132 ÷ 6 = 22۔", "22 اشیا", "ur"),
("ایک طالب علم نے 4 دن روزانہ 25 منٹ مطالعہ کیا اور پانچویں دن 40 منٹ۔ کل وقت گھنٹوں میں کتنا ہے؟", "4 × 25 = 100 منٹ؛ 100 + 40 = 140 منٹ؛ 140 ÷ 60 = 2 گھنٹے اور 20 منٹ۔", "2 گھنٹے 20 منٹ", "ur"),
("600 روپے میں 20 فیصد اضافہ کریں، پھر نئی رقم میں سے 50 روپے کم کریں۔ جواب کیا ہے؟", "600 کا 20 فیصد 120 ہے؛ 600 + 120 = 720؛ 720 - 50 = 670۔", "670 روپے", "ur")],
"transitive-deduction": [
("All verified files have a checksum. File M is verified. What must be true?", "The universal rule applies to M because M is verified; therefore M has a checksum.", "File M has a checksum", "en"),
("Every mentor is a member; no guest is a member. Can a guest be a mentor?", "A mentor must be a member, while a guest is not a member. The two conditions cannot both hold.", "No", "en"),
("All A are B, and some B are C. Does it follow that some A are C?", "The B items that are C may be different from the A items. The overlap is not guaranteed.", "No", "en")],
"ordering-constraints": [
("P must precede Q; R must follow Q; S must precede P. Give the forced order.", "S < P < Q < R is a single chain.", "S, P, Q, R", "en"),
("Tasks A and B must finish before C. D must finish before B. Which task is definitely first?", "D precedes B, and B precedes C. A also precedes C but is not ordered against D; therefore D is not necessarily first overall.", "No unique first task", "en"),
("L is before M, N is after M, and O is before L. Which task is last?", "O < L < M < N, so N is last.", "N", "en")],
"python-code-tracing": [
("What is printed?\na = [1, 2]\nb = a[:]\nb.append(3)\nprint(a, b)", "b is a shallow copy of a, so appending to b does not change a.", "[1, 2] [1, 2, 3]", "en"),
("What is printed?\ntotal = 0\nfor n in range(1, 5):\n    if n % 2 == 0:\n        total += n\nprint(total)", "Only 2 and 4 are even; total = 2 + 4 = 6.", "6", "en"),
("What is printed?\ndef add(x, items=None):\n    items = [] if items is None else items\n    items.append(x)\n    return items\nprint(add(1), add(2))", "Each call creates its own list because the default is None.", "[1] [2]", "en")],
"conditional-logic": [
("If a file is encrypted, a key is required. No key is available. What follows?", "An encrypted file requires a key. Since no key is available, the file cannot be decrypted under this rule.", "It cannot be decrypted", "en"),
("Every successful build has a report. Build X has no report. Can X be classified as successful?", "Successful build implies report. By contraposition, no report means the build was not successful.", "No", "en"),
("A request is accepted only if it is valid and authorized. It is valid but unauthorized. Is it accepted?", "Both validity and authorization are necessary. Authorization is false, so acceptance condition fails.", "No", "en")],
}

def build_seed_bank():
    rows = []
    for category, cases in BANK.items():
        for index, (question, solution, expected, language) in enumerate(cases):
            if language in ("python", "sql"):
                if language == "python": ast.parse(solution)
                else: assert solution.lstrip().upper().startswith("SELECT ")
            canonical = "\n".join((category, question, solution, expected, language))
            task_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            group = "coding" if category in {
                "python-functions","debugging","algorithms","data-structures","unit-testing","code-review",
                "software-design","sql-data-modeling","state-machines","file-processing","api-design","plugin-architecture"
            } else "reasoning"
            rows.append({
                "task_id": task_id, "prompt": f"Skill: {category}. Solve and verify the task.\n{question}",
                "text": f"Category: {category}\nProblem: {question}\nSolution: {solution}\nExpected result: {expected}",
                "solution": solution, "solution_language": language if group == "coding" else "reasoning",
                "expected_answer": expected, "explanation": solution, "category": category,
                "locale": language if language in ("en","ur","roman-ur") else "en",
                "language": language if language in ("en","ur","roman-ur") else "en",
                "source": SOURCE, "license": LICENSE, "source_type": "project-authored-synthetic",
                "generator_version": "1.0.0-priority-expansion",
            })
    if len({r["task_id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate priority expansion task IDs")
    return rows

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = build_seed_bank()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(json.dumps({"records": len(rows), "skills": len(BANK), "coding_skills": 12, "reasoning_skills": 7}, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
