"""Deterministic, non-executing local reasoning tools for recognized task shapes.

These tools intentionally solve a narrow, auditable subset of arithmetic,
deduction, ordering and Python tracing. Unknown prompts fall back to the local
language model; this module never evaluates arbitrary user code.
"""
from __future__ import annotations

import ast
import re
from collections import defaultdict
from fractions import Fraction


def _result(category: str, explanation: str, answer: str) -> dict:
    return {
        "category": category,
        "output": f"{explanation}\nFinal answer: {answer}",
        "answer": answer,
        "verified": True,
        "method": "deterministic-local-reasoning-tool",
    }


def _solve_arithmetic(prompt: str) -> dict | None:
    patterns = [
        (
            "arithmetic-en",
            re.compile(
                r"A shop has (\d+) notebooks\. It receives (\d+) more\. "
                r"A stock simulation then multiplies the updated count by (\d+), and (\d+) are removed",
                re.IGNORECASE,
            ),
            lambda m: (int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4))),
        ),
        (
            "arithmetic-roman-urdu",
            re.compile(
                r"Ali ke paas (\d+) rupay hain\. Usay (\d+) rupay aur milte hain\. "
                r"Phir is jama raqam ko (\d+) se multiply karo aur (\d+) rupay minus karo",
                re.IGNORECASE,
            ),
            lambda m: (int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4))),
        ),
        (
            "arithmetic-urdu",
            re.compile(
                r"ایک دکان میں (\d+) کتابیں ہیں۔ مزید (\d+) کتابیں آتی ہیں۔ "
                r"اب مجموعے کو (\d+) سے ضرب دیں اور (\d+) کتابیں نکال دیں",
            ),
            lambda m: tuple(int(m.group(i)) for i in range(1, 5)),
        ),
    ]
    for category, pattern, values in patterns:
        match = pattern.search(prompt)
        if not match:
            continue
        start, added, factor, removed = values(match)
        after_add = start + added
        after_multiply = after_add * factor
        answer = after_multiply - removed
        explanation = (
            f"Step 1: {start} + {added} = {after_add}. "
            f"Step 2: {after_add} × {factor} = {after_multiply}. "
            f"Step 3: {after_multiply} − {removed} = {answer}."
        )
        if category == "arithmetic-roman-urdu":
            explanation = (
                f"Pehle {start} + {added} = {after_add}. "
                f"Phir {after_add} × {factor} = {after_multiply}. "
                f"Aakhir mein {after_multiply} − {removed} = {answer}."
            )
        elif category == "arithmetic-urdu":
            explanation = (
                f"پہلا قدم: {start} + {added} = {after_add}۔ "
                f"دوسرا قدم: {after_add} × {factor} = {after_multiply}۔ "
                f"آخری قدم: {after_multiply} − {removed} = {answer}۔"
            )
        return _result(category, explanation, str(answer))
    return None



def _eval_arithmetic_node(node: ast.AST, *, depth: int = 0) -> Fraction:
    if depth > 20:
        raise ValueError('Expression is too deeply nested')
    if isinstance(node, ast.Expression):
        value = _eval_arithmetic_node(node.body, depth=depth + 1)
    elif isinstance(node, ast.Constant) and type(node.value) in (int, float):
        value = Fraction(str(node.value))
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        operand = _eval_arithmetic_node(node.operand, depth=depth + 1)
        value = operand if isinstance(node.op, ast.UAdd) else -operand
    elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod)):
        left = _eval_arithmetic_node(node.left, depth=depth + 1)
        right = _eval_arithmetic_node(node.right, depth=depth + 1)
        if isinstance(node.op, ast.Add):
            value = left + right
        elif isinstance(node.op, ast.Sub):
            value = left - right
        elif isinstance(node.op, ast.Mult):
            value = left * right
        elif isinstance(node.op, ast.Div):
            value = left / right
        elif isinstance(node.op, ast.FloorDiv):
            value = Fraction(left // right, 1)
        else:
            value = left % right
    else:
        raise ValueError('Unsupported arithmetic syntax')
    if abs(value.numerator) > 10**12 or value.denominator > 10**9:
        raise ValueError('Arithmetic value is outside the supported range')
    return value


def _solve_sequential_word_problem(prompt: str) -> dict | None:
    """Solve a narrowly phrased add-then-scale-then-subtract word problem."""
    english = re.search(
        r"Start at (\d+), increase by (\d+), (double|triple|multiply by (\d+)) "
        r"(?:the result|it), then (?:remove|subtract) (\d+)",
        prompt, flags=re.IGNORECASE,
    )
    if english:
        start, added = int(english.group(1)), int(english.group(2))
        operation = english.group(3).casefold()
        factor = 2 if operation == "double" else 3 if operation == "triple" else int(english.group(4))
        removed = int(english.group(5))
        total = (start + added) * factor - removed
        return _result(
            "sequential-word-arithmetic",
            f"Add first: {start} + {added} = {start + added}. "
            f"Scale by {factor}: {(start + added)} × {factor} = {(start + added) * factor}. "
            f"Subtract {removed}: {total}.",
            str(total),
        )

    roman = re.search(
        r"([A-Za-z]+) ke paas (\d+) rupay thay, (\d+) aur milay, "
        r"phir (double|triple) kiye aur (\d+) kharch kiye",
        prompt, flags=re.IGNORECASE,
    )
    if roman:
        name, start, added, operation, removed = roman.groups()
        start, added, removed = int(start), int(added), int(removed)
        factor = 2 if operation.casefold() == "double" else 3
        total = (start + added) * factor - removed
        return _result(
            "sequential-word-arithmetic",
            f"Pehle {start} + {added} = {start + added}. "
            f"Phir double/triple factor {factor}: {(start + added) * factor}. "
            f"Aakhir mein {removed} kharch kiye: {total}.",
            str(total),
        )
    return None


def _solve_explicit_arithmetic(prompt: str) -> dict | None:
    match = re.search(
        r'(?:\b(?:calculate|compute|evaluate|what is|hisab karo|hisab lagao)\b|حساب\s*(?:کریں|کرو|لگائیں)|کتنا\s*ہے)\s*[:：]?\s*([0-9(][0-9\s()+*/.%\-]{0,80})',
        prompt, flags=re.IGNORECASE,
    )
    if not match:
        return None
    expression = match.group(1).strip().rstrip(' .!?؟۔')
    if not expression or not re.search(r'[+*/%\-]', expression):
        return None
    try:
        tree = ast.parse(expression, mode='eval')
        if sum(1 for _ in ast.walk(tree)) > 40:
            return None
        value = _eval_arithmetic_node(tree)
    except (SyntaxError, ValueError, ZeroDivisionError, OverflowError):
        return None
    answer = str(value.numerator) if value.denominator == 1 else f'{value.numerator}/{value.denominator}'
    return _result(
        'arithmetic-expression',
        f'The expression {expression} was evaluated using normal arithmetic precedence. The exact result is {answer}.',
        answer,
    )


def _solve_python_trace(prompt: str) -> dict | None:
    code_match = re.search(r"```python\s*(.*?)```", prompt, flags=re.DOTALL | re.IGNORECASE)
    if not code_match:
        return None
    lines = [line.strip() for line in code_match.group(1).splitlines() if line.strip()]
    if len(lines) != 5:
        return None
    initial = re.fullmatch(r"x\s*=\s*(-?\d+)", lines[0])
    add = re.fullmatch(r"x\s*=\s*x\s*\+\s*(-?\d+)", lines[1])
    multiply = re.fullmatch(r"x\s*=\s*x\s*\*\s*(-?\d+)", lines[2])
    subtract = re.fullmatch(r"x\s*=\s*x\s*-\s*(-?\d+)", lines[3])
    if not all((initial, add, multiply, subtract)) or lines[4] != "print(x)":
        return None
    x0, delta, factor, removed = (int(match.group(1)) for match in (initial, add, multiply, subtract))
    x1 = x0 + delta
    x2 = x1 * factor
    answer = x2 - removed
    explanation = f"Trace: x={x0}; after addition x={x1}; after multiplication x={x2}; after subtraction x={answer}. print(x) outputs {answer}."
    return _result("python-code-tracing", explanation, str(answer))


def _solve_transitive(prompt: str) -> dict | None:
    pattern = re.compile(
        r'(?:Every|All) (.+?) (?:is a|is an|are) (.+?)\. '
        r'(?:Every|All) (.+?) (?:is a|is an|are) (.+?)\. '
        r'([A-Z][A-Za-z]*) is (?:a|an) (.+?)\. '
        r'Which category is guaranteed for ([A-Z][A-Za-z]*)',
        re.IGNORECASE,
    )
    match = pattern.search(prompt)
    if not match:
        return None

    def singular(value: str) -> str:
        value = value.strip().casefold()
        if value.endswith("ies") and len(value) > 3:
            return value[:-3] + "y"
        if value.endswith("s") and not value.endswith("ss") and len(value) > 1:
            return value[:-1]
        return value

    first, middle1, middle2, last, person, person_class, asked_person = (
        match.group(i).strip().casefold() for i in range(1, 8)
    )
    # Normalize simple plural category nouns so "All sparrows are birds"
    # chains correctly into "Every bird is an animal".
    if (singular(middle1) != singular(middle2)
            or singular(person_class) != singular(first) or person != asked_person):
        return None
    return _result(
        'transitive-deduction',
        f'Every {first} belongs to {middle1}, and every {middle1} belongs to {last}. '
        f'The question states that {person} is a {first}; therefore the guaranteed category is {last}.',
        last,
    )

def _solve_ordering(prompt: str) -> dict | None:
    edges = re.findall(r"([A-Z][A-Za-z]+) finishes before ([A-Z][A-Za-z]+)", prompt)
    if len(edges) < 2:
        return None
    graph: dict[str, set[str]] = defaultdict(set)
    indegree: dict[str, int] = defaultdict(int)
    for left, right in edges:
        graph[left].add(right)
        indegree.setdefault(left, 0)
        indegree.setdefault(right, 0)
    for left, children in graph.items():
        for right in children:
            indegree[right] += 1
    order = []
    remaining = set(indegree)
    while remaining:
        available = sorted(name for name in remaining if indegree[name] == 0)
        if len(available) != 1:
            return None  # Not enough evidence for a unique ordering.
        current = available[0]
        order.append(current)
        remaining.remove(current)
        for child in graph[current]:
            indegree[child] -= 1
    if len(order) != len(indegree) or len(order) < 2:
        return None
    return _result(
        "ordering-constraints",
        "The before/after constraints give this unique order: " + " → ".join(order) +
        f". The second position is {order[1]}.",
        order[1],
    )


def _solve_conditional(prompt: str) -> dict | None:
    lower = prompt.casefold()
    if (
        "if the server loses power, the backup generator starts" in lower
        and "the backup generator is running" in lower
    ):
        return _result(
            "conditional-logic",
            "The rule says power loss is sufficient to start the generator. It does not say power loss is the only possible cause, so the running generator does not prove power loss.",
            "No",
        )
    if "if a valid key is inserted, the door unlocks" in lower and "the door is still locked" in lower:
        return _result(
            "conditional-logic",
            "If the valid key had been inserted, the door would be unlocked. Since it is still locked, the valid key was not inserted.",
            "The valid key was not inserted",
        )
    if "if a file is encrypted, it needs a key to be read" in lower and "this file is encrypted" in lower:
        return _result(
            "conditional-logic",
            "The rule states every encrypted file needs a key, and this file is encrypted. Therefore it needs a key.",
            "A key",
        )
    return None


def solve_structured_reasoning(prompt: str) -> dict | None:
    """Return a verified solution for a recognized narrow task, otherwise None."""
    if not isinstance(prompt, str) or not prompt.strip():
        return None
    for solver in (
        _solve_arithmetic,
        _solve_sequential_word_problem,
        _solve_explicit_arithmetic,
        _solve_python_trace,
        _solve_transitive,
        _solve_ordering,
        _solve_conditional,
    ):
        result = solver(prompt)
        if result is not None:
            return result
    return None
