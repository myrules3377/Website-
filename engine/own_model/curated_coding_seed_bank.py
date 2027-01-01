"""Hand-authored, diverse coding seed tasks; no network or external corpus imports."""
from __future__ import annotations
import ast
import hashlib
import json
from pathlib import Path

SOURCE = "MY OWN VIP AI CODE STUDIO hand-authored coding seed bank"
LICENSE = "CC0-1.0"

# Each entry is a distinct task archetype with a complete reference implementation.
BANK = {
"python-functions": [
("Validate a percentage and clamp it to the inclusive range 0..100.", "def clamp_percent(value: int) -> int:\n    if not isinstance(value, int):\n        raise TypeError('integer required')\n    return max(0, min(100, value))\n\nprint(clamp_percent(135))", "100"),
("Return the first non-empty trimmed label, or a fallback.", "def choose_label(labels: list[str], fallback: str) -> str:\n    for label in labels:\n        cleaned = label.strip()\n        if cleaned:\n            return cleaned\n    return fallback\n\nprint(choose_label([' ', ' VIP '], 'unknown'))", "VIP"),
("Compute a running total without modifying the input.", "def running_totals(values: list[int]) -> list[int]:\n    total = 0\n    result = []\n    for value in values:\n        total += value\n        result.append(total)\n    return result\n\nprint(running_totals([2, -1, 4]))", "[2, 1, 5]"),
("Safely divide two numbers and return None for a zero denominator.", "def safe_divide(numerator: float, denominator: float) -> float | None:\n    if denominator == 0:\n        return None\n    return numerator / denominator\n\nprint(safe_divide(9, 3))", "3.0"),
("Group words by their first lowercase character.", "def group_by_initial(words: list[str]) -> dict[str, list[str]]:\n    groups: dict[str, list[str]] = {}\n    for word in words:\n        if word:\n            key = word[0].lower()\n            groups.setdefault(key, []).append(word)\n    return groups\n\nprint(group_by_initial(['Apple', 'ant', 'Berry']))", "{'a': ['Apple', 'ant'], 'b': ['Berry']}"),
],
"debugging": [
("Fix the off-by-one loop so every item is included.", "def collect_indexes(items: list[str]) -> list[int]:\n    indexes = []\n    for index in range(len(items)):\n        indexes.append(index)\n    return indexes\n\nprint(collect_indexes(['a', 'b', 'c']))", "[0, 1, 2]"),
("Avoid sharing a mutable default list between calls.", "def add_value(value: int, items: list[int] | None = None) -> list[int]:\n    result = [] if items is None else list(items)\n    result.append(value)\n    return result\n\nprint(add_value(3))", "[3]"),
("Handle a missing dictionary key without raising KeyError.", "def read_score(scores: dict[str, int], name: str) -> int:\n    return scores.get(name, 0)\n\nprint(read_score({'Ali': 8}, 'Sara'))", "0"),
("Sort records by score descending, then name ascending.", "def rank(records: list[tuple[str, int]]) -> list[tuple[str, int]]:\n    return sorted(records, key=lambda row: (-row[1], row[0]))\n\nprint(rank([('Zed', 4), ('Amy', 4), ('Bo', 7)]))", "[('Bo', 7), ('Amy', 4), ('Zed', 4)]"),
("Return an empty result for empty input before calculating a mean.", "def mean(values: list[float]) -> float | None:\n    if not values:\n        return None\n    return sum(values) / len(values)\n\nprint(mean([]))", "None"),
],
"algorithms": [
("Find two distinct indexes whose values sum to the target.", "def two_sum(values: list[int], target: int) -> tuple[int, int] | None:\n    seen = {}\n    for index, value in enumerate(values):\n        needed = target - value\n        if needed in seen:\n            return (seen[needed], index)\n        seen[value] = index\n    return None\n\nprint(two_sum([4, 7, 1, 9], 8))", "(0, 2)"),
("Merge two already sorted integer lists.", "def merge_sorted(left: list[int], right: list[int]) -> list[int]:\n    i = j = 0\n    merged = []\n    while i < len(left) and j < len(right):\n        if left[i] <= right[j]:\n            merged.append(left[i]); i += 1\n        else:\n            merged.append(right[j]); j += 1\n    return merged + left[i:] + right[j:]\n\nprint(merge_sorted([1, 4], [2, 3]))", "[1, 2, 3, 4]"),
("Use binary search to return the insertion position.", "def insertion_point(items: list[int], target: int) -> int:\n    low, high = 0, len(items)\n    while low < high:\n        middle = (low + high) // 2\n        if items[middle] < target:\n            low = middle + 1\n        else:\n            high = middle\n    return low\n\nprint(insertion_point([2, 5, 8], 6))", "2"),
("Find the maximum sum of a contiguous non-empty subarray.", "def max_subarray(values: list[int]) -> int:\n    best = current = values[0]\n    for value in values[1:]:\n        current = max(value, current + value)\n        best = max(best, current)\n    return best\n\nprint(max_subarray([-2, 3, -1, 4, -5]))", "6"),
("Return the number of connected components in an undirected graph.", "def component_count(graph: dict[int, list[int]]) -> int:\n    visited = set()\n    count = 0\n    for node in graph:\n        if node not in visited:\n            count += 1\n            stack = [node]\n            while stack:\n                current = stack.pop()\n                if current in visited:\n                    continue\n                visited.add(current)\n                stack.extend(graph[current])\n    return count\n\nprint(component_count({1:[2], 2:[1], 3:[]}))", "2"),
],
"data-structures": [
("Implement a stack with push and pop operations.", "class Stack:\n    def __init__(self):\n        self._items = []\n    def push(self, value):\n        self._items.append(value)\n    def pop(self):\n        if not self._items:\n            raise IndexError('empty stack')\n        return self._items.pop()\n\nstack = Stack(); stack.push(4); print(stack.pop())", "4"),
("Maintain insertion order while removing duplicates.", "def unique_in_order(items: list[str]) -> list[str]:\n    seen = set()\n    result = []\n    for item in items:\n        if item not in seen:\n            seen.add(item); result.append(item)\n    return result\n\nprint(unique_in_order(['a', 'b', 'a']))", "['a', 'b']"),
("Build a queue using two stacks.", "class Queue:\n    def __init__(self):\n        self.inbox, self.outbox = [], []\n    def put(self, value):\n        self.inbox.append(value)\n    def get(self):\n        if not self.outbox:\n            while self.inbox:\n                self.outbox.append(self.inbox.pop())\n        if not self.outbox:\n            raise IndexError('empty queue')\n        return self.outbox.pop()\n\nq = Queue(); q.put('first'); q.put('second'); print(q.get())", "first"),
("Count values using a dictionary without repeated list scans.", "def count_values(items: list[str]) -> dict[str, int]:\n    counts = {}\n    for item in items:\n        counts[item] = counts.get(item, 0) + 1\n    return counts\n\nprint(count_values(['x', 'y', 'x']))", "{'x': 2, 'y': 1}"),
("Represent a directed graph with adjacency lists.", "def add_edge(graph: dict[str, list[str]], start: str, end: str) -> None:\n    graph.setdefault(start, []).append(end)\n    graph.setdefault(end, [])\n\ngraph = {}; add_edge(graph, 'A', 'B'); print(graph)", "{'A': ['B'], 'B': []}"),
],
"unit-testing": [
("Write boundary assertions for an inclusive range validator.", "def in_range(value: int, low: int, high: int) -> bool:\n    return low <= value <= high\n\nassert in_range(0, 0, 5)\nassert in_range(5, 0, 5)\nassert not in_range(6, 0, 5)\nprint('3 assertions passed')", "3 assertions passed"),
("Test that a parser rejects malformed integer text.", "def parse_count(raw: str) -> int:\n    value = int(raw)\n    if value < 0:\n        raise ValueError('negative count')\n    return value\n\ntry:\n    parse_count('abc')\nexcept ValueError:\n    print('invalid input rejected')", "invalid input rejected"),
("Test stable ordering when sort keys are equal.", "def sort_names(names: list[str]) -> list[str]:\n    return sorted(names, key=str.casefold)\n\nassert sort_names(['b', 'A', 'a']) == ['A', 'a', 'b']\nprint('stable-order test passed')", "stable-order test passed"),
("Test that a failed validation does not mutate the original list.", "def append_positive(values: list[int], value: int) -> list[int]:\n    if value <= 0:\n        raise ValueError('positive value required')\n    return values + [value]\n\nsource = [1, 2]\ntry:\n    append_positive(source, 0)\nexcept ValueError:\n    pass\nassert source == [1, 2]\nprint('mutation test passed')", "mutation test passed"),
("Test a function with an empty collection and a singleton.", "def first_or_none(items: list[str]) -> str | None:\n    return items[0] if items else None\n\nassert first_or_none([]) is None\nassert first_or_none(['only']) == 'only'\nprint('empty and singleton tests passed')", "empty and singleton tests passed"),
],
"code-review": [
("Review and fix a function that exposes its internal list.", "def get_items(items: list[str]) -> list[str]:\n    return list(items)\n\nsource = ['safe']\ncopy = get_items(source); copy.append('change')\nprint(source)", "['safe']"),
("Validate a numeric input and reject booleans explicitly.", "def positive_integer(value: object) -> bool:\n    return isinstance(value, int) and not isinstance(value, bool) and value > 0\n\nprint(positive_integer(True), positive_integer(3))", "False True"),
("Replace broad exception swallowing with a narrow error contract.", "def to_number(raw: str) -> float | None:\n    try:\n        return float(raw)\n    except ValueError:\n        return None\n\nprint(to_number('bad'))", "None"),
("Remove hidden global state from a counter function.", "def next_counter(current: int) -> int:\n    return current + 1\n\nprint(next_counter(9))", "10"),
("Avoid repeated linear membership checks by using a set.", "def common_count(left: list[int], right: list[int]) -> int:\n    right_values = set(right)\n    return sum(value in right_values for value in left)\n\nprint(common_count([1, 2, 2, 3], [2, 3]))", "3"),
],
"software-design": [
("Use a strategy function to calculate different discounts.", "def final_price(price: float, discount) -> float:\n    if price < 0:\n        raise ValueError('negative price')\n    return discount(price)\n\ndef seasonal(price):\n    return price * 0.9\n\nprint(final_price(100, seasonal))", "90.0"),
("Separate validation from formatting in a small service.", "def validate_name(name: str) -> str:\n    cleaned = name.strip()\n    if not cleaned:\n        raise ValueError('name required')\n    return cleaned\n\ndef format_greeting(name: str) -> str:\n    return f'Hello, {validate_name(name)}'\n\nprint(format_greeting(' VIP '))", "Hello, VIP"),
("Inject a clock value instead of reading global time.", "def is_expired(expiry: int, now: int) -> bool:\n    return now >= expiry\n\nprint(is_expired(100, 100))", "True"),
("Return immutable configuration defaults to avoid shared mutation.", "def default_features() -> tuple[str, ...]:\n    return ('search', 'export')\n\nprint(default_features())", "('search', 'export')"),
("Model a repository boundary with a small in-memory implementation.", "class MemoryStore:\n    def __init__(self):\n        self._data = {}\n    def save(self, key: str, value: str) -> None:\n        self._data[key] = value\n    def load(self, key: str) -> str | None:\n        return self._data.get(key)\n\nstore = MemoryStore(); store.save('theme', 'dark'); print(store.load('theme'))", "dark"),
],
"sql-data-modeling": [
("Write a read-only query that groups invoices by status.", "SELECT status, COUNT(*) AS total FROM invoices GROUP BY status ORDER BY status;", "Grouped counts by status"),
("Find customers who have no matching order using an anti-join.", "SELECT c.customer_id FROM customers AS c LEFT JOIN orders AS o ON o.customer_id = c.customer_id WHERE o.order_id IS NULL;", "Customers without orders"),
("Calculate monthly revenue from paid invoices.", "SELECT month, SUM(amount) AS revenue FROM paid_invoice_months GROUP BY month ORDER BY month;", "Monthly paid revenue"),
("Detect duplicate email values without exposing unrelated columns.", "SELECT email, COUNT(*) AS occurrences FROM customers GROUP BY email HAVING COUNT(*) > 1;", "Duplicate email groups"),
("Select the latest event for each account using a window function.", "SELECT account_id, event_time, event_type FROM (SELECT account_id, event_time, event_type, ROW_NUMBER() OVER (PARTITION BY account_id ORDER BY event_time DESC) AS rn FROM account_events) AS ranked WHERE rn = 1;", "Latest event per account"),
],
"state-machines": [
("Implement allowed order transitions and reject invalid transitions.", "TRANSITIONS = {'new': {'pay': 'paid'}, 'paid': {'ship': 'shipped'}, 'shipped': {}}\ndef move(state, event):\n    if event not in TRANSITIONS.get(state, {}):\n        raise ValueError('invalid transition')\n    return TRANSITIONS[state][event]\n\nprint(move('new', 'pay'))", "paid"),
("Make a terminal state immutable.", "TERMINAL = {'closed', 'cancelled'}\ndef transition(state: str, event: str) -> str:\n    if state in TERMINAL:\n        return state\n    return {'finish': 'closed', 'stop': 'cancelled'}.get(event, state)\n\nprint(transition('closed', 'finish'))", "closed"),
("Track a multi-step workflow with explicit state data.", "def next_step(state: dict[str, int]) -> dict[str, int]:\n    return {'completed': state['completed'] + 1, 'total': state['total']}\n\nprint(next_step({'completed': 1, 'total': 3}))", "{'completed': 2, 'total': 3}"),
("Check a state invariant before accepting a transition.", "def reserve(available: int, requested: int) -> int:\n    if requested <= 0 or requested > available:\n        raise ValueError('reservation violates inventory invariant')\n    return available - requested\n\nprint(reserve(8, 3))", "5"),
("Represent a finite-state parser for a two-symbol token.", "def parse_token(token: str) -> bool:\n    state = 'start'\n    for char in token:\n        if state == 'start' and char == 'A': state = 'seen_a'\n        elif state == 'seen_a' and char == 'B': state = 'done'\n        else: return False\n    return state == 'done'\n\nprint(parse_token('AB'))", "True"),
],
"file-processing": [
("Parse CSV text and sum a numeric column.", "import csv\nfrom io import StringIO\n\ndef sum_amounts(source: str) -> int:\n    rows = csv.DictReader(StringIO(source))\n    return sum(int(row['amount']) for row in rows)\n\nprint(sum_amounts('name,amount\\na,3\\nb,4\\n'))", "7"),
("Parse JSON text and return a safe default for a missing field.", "import json\n\ndef read_title(source: str) -> str:\n    payload = json.loads(source)\n    return str(payload.get('title', 'Untitled'))\n\nprint(read_title('{\"title\":\"Report\"}'))", "Report"),
("Normalize line endings and remove blank lines.", "def clean_lines(source: str) -> list[str]:\n    normalized = source.replace('\\r\\n', '\\n').replace('\\r', '\\n')\n    return [line.strip() for line in normalized.split('\\n') if line.strip()]\n\nprint(clean_lines('a\\r\\n\\r\\nb\\n'))", "['a', 'b']"),
("Validate a record before adding it to an output collection.", "def valid_rows(rows: list[dict]) -> list[dict]:\n    return [row for row in rows if isinstance(row.get('id'), int) and row['id'] > 0]\n\nprint(valid_rows([{'id': 1}, {'id': 0}, {'name': 'x'}]))", "[{'id': 1}]"),
("Process values incrementally without storing a second full copy.", "def positive_total(values) -> int:\n    total = 0\n    for value in values:\n        if value > 0:\n            total += value\n    return total\n\nprint(positive_total(iter([-2, 5, 3])))", "8"),
],
"api-design": [
("Validate pagination inputs and cap page size.", "def pagination(page: int, size: int) -> tuple[int, int]:\n    if page < 1:\n        raise ValueError('page must be positive')\n    return page, min(max(size, 1), 100)\n\nprint(pagination(2, 500))", "(2, 100)"),
("Return a consistent success or validation-error response.", "def response(name: str) -> dict:\n    if not name.strip():\n        return {'ok': False, 'error': {'code': 'invalid_name'}}\n    return {'ok': True, 'data': {'name': name.strip()}}\n\nprint(response(' '))", "{'ok': False, 'error': {'code': 'invalid_name'}}"),
("Make a create operation idempotent using a request key.", "def create_once(store: dict, key: str, value: str) -> str:\n    if key not in store:\n        store[key] = value\n    return store[key]\n\ncache = {}; create_once(cache, 'req-1', 'saved'); print(create_once(cache, 'req-1', 'duplicate'))", "saved"),
("Validate allowed sort fields rather than interpolating arbitrary input.", "def sort_clause(field: str) -> str:\n    allowed = {'name', 'created_at'}\n    if field not in allowed:\n        raise ValueError('unsupported sort field')\n    return 'ORDER BY ' + field\n\nprint(sort_clause('name'))", "ORDER BY name"),
("Build a cursor page from a stable ordered sequence.", "def cursor_page(items: list[int], after: int, limit: int) -> list[int]:\n    return [item for item in items if item > after][:max(0, limit)]\n\nprint(cursor_page([1, 2, 3, 4], 2, 2))", "[3, 4]"),
],
"plugin-architecture": [
("Define a plugin protocol and call an implementation through it.", "class Formatter:\n    def format(self, value: str) -> str:\n        raise NotImplementedError\n\nclass UpperFormatter(Formatter):\n    def format(self, value: str) -> str:\n        return value.upper()\n\nprint(UpperFormatter().format('vip'))", "VIP"),
("Register plugins by unique name and reject collisions.", "def register(registry: dict, name: str, plugin) -> None:\n    if name in registry:\n        raise ValueError('plugin already registered')\n    registry[name] = plugin\n\nplugins = {}; register(plugins, 'csv', object()); print(sorted(plugins))", "['csv']"),
("Isolate a plugin failure so later plugins still run.", "def run_all(plugins, value):\n    results = []\n    for plugin in plugins:\n        try:\n            results.append(plugin(value))\n        except Exception:\n            results.append('plugin-error')\n    return results\n\nprint(run_all([lambda x: x + '!', lambda x: 1 / 0], 'ok'))", "['ok!', 'plugin-error']"),
("Check declared capabilities before invoking an optional feature.", "def invoke(plugin: dict, capability: str, value: str) -> str:\n    if capability not in plugin.get('capabilities', set()):\n        raise PermissionError('capability not granted')\n    return plugin['run'](value)\n\nplugin = {'capabilities': {'format'}, 'run': str.upper}; print(invoke(plugin, 'format', 'vip'))", "VIP"),
("Run plugin setup and teardown through an explicit lifecycle.", "class Plugin:\n    def __init__(self): self.ready = False\n    def start(self): self.ready = True\n    def stop(self): self.ready = False\n\np = Plugin(); p.start(); p.stop(); print(p.ready)", "False"),
],
}

def build_seed_bank() -> list[dict]:
    rows = []
    for category, cases in BANK.items():
        for index, (task, solution, expected) in enumerate(cases):
            language = "sql" if category == "sql-data-modeling" else "python"
            prompt = f"Skill: {category}. Scenario: {task}"
            canonical = "\n".join((category, prompt, solution, expected))
            row = {
                "task_id": hashlib.sha256(canonical.encode()).hexdigest(),
                "prompt": prompt,
                "text": f"Category: {category}\nPrompt: {prompt}\nReference solution:\n{solution}\nExpected result: {expected}",
                "solution": solution,
                "solution_language": language,
                "expected_answer": expected,
                "category": category,
                "locale": "en",
                "language": "en",
                "source": SOURCE,
                "license": LICENSE,
                "source_type": "project-authored-synthetic",
                "generator_version": "1.0.0-curated-seed",
            }
            if language == "python":
                ast.parse(solution)
            elif not solution.lstrip().upper().startswith("SELECT "):
                raise ValueError(f"Non-read-only SQL seed in {category}")
            rows.append(row)
    if len({row["task_id"] for row in rows}) != len(rows):
        raise ValueError("Duplicate seed task IDs")
    return rows


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = build_seed_bank()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    print(json.dumps({"records": len(rows), "per_skill": 5, "skills": len(BANK), "external_sources": 0}, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
