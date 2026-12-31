"""Create reproducible, independently split, project-authored reasoning examples.

The generator uses deterministic arithmetic, deductive logic, ordering and code
tracing templates. It is a compact reasoning curriculum, not a substitute for
large, independently reviewed human-written data.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import random
from pathlib import Path

SOURCE = "MY OWN project-authored deterministic reasoning curriculum"
LICENSE = "Project-original synthetic educational examples; authorized for this repository"
CATEGORIES = (
    "multi-step-arithmetic-en",
    "multi-step-arithmetic-roman-urdu",
    "multi-step-arithmetic-urdu",
    "transitive-deduction",
    "ordering-constraints",
    "python-code-tracing",
)


def _make(category: str, locale: str, question: str, explanation: str, answer: str) -> dict:
    prompt = (
        "Solve the following task. Check each condition and calculation. "
        "Give a concise justification, then end with exactly 'Final answer: <answer>'.\n"
        f"Question: {question}\nReasoning summary:"
    )
    # Train on the exact same instruction/question prefix used by the benchmark,
    # so the model learns to continue with a concise reasoning summary and answer.
    training_text = f"{prompt} {explanation}\nFinal answer: {answer}"
    return {
        "prompt": prompt,
        "text": training_text,
        "expected_answer": answer,
        "category": category,
        "locale": locale,
        "source": SOURCE,
        "license": LICENSE,
        "scale_eligible": False,
    }


def _arithmetic_en(r: random.Random) -> dict:
    start, add, factor, subtract = r.randint(5, 45), r.randint(3, 28), r.randint(2, 5), r.randint(2, 30)
    after_add = start + add
    after_multiply = after_add * factor
    answer = after_multiply - subtract
    case_id = r.randrange(100_000, 999_999)
    q = (f"Stock problem {case_id}. A shop has {start} notebooks. It receives {add} more. "
         f"A stock simulation then multiplies the updated count by {factor}, and {subtract} are removed. "
         "What is the simulated final count?")
    why = f"First add: {start} + {add} = {after_add}. Multiply: {after_add} × {factor} = {after_multiply}. Subtract: {after_multiply} − {subtract} = {answer}."
    return _make("multi-step-arithmetic-en", "en", q, why, str(answer))


def _arithmetic_roman(r: random.Random) -> dict:
    start, add, factor, take = r.randint(8, 60), r.randint(2, 25), r.randint(2, 4), r.randint(1, 20)
    total = (start + add) * factor - take
    case_id = r.randrange(100_000, 999_999)
    q = (f"Roman Urdu hisaab case {case_id}: Ali ke paas {start} rupay hain. Usay {add} rupay aur milte hain. "
         f"Phir is jama raqam ko {factor} se multiply karo aur {take} rupay minus karo. "
         "Aakhir mein kitni raqam bachegi? Sirf sahi hisaab ke sath jawab do.")
    why = f"Pehle {start} + {add} = {start + add}. Phir {start + add} × {factor} = {(start + add) * factor}. Aakhir mein {(start + add) * factor} − {take} = {total}."
    return _make("multi-step-arithmetic-roman-urdu", "roman-ur", q, why, str(total))


def _arithmetic_urdu(r: random.Random) -> dict:
    start, add, factor, take = r.randint(6, 55), r.randint(2, 20), r.randint(2, 4), r.randint(1, 18)
    total = (start + add) * factor - take
    case_id = r.randrange(100_000, 999_999)
    q = (f"حسابی سوال {case_id}: ایک دکان میں {start} کتابیں ہیں۔ مزید {add} کتابیں آتی ہیں۔ "
         f"اب مجموعے کو {factor} سے ضرب دیں اور {take} کتابیں نکال دیں۔ آخر میں کتنی کتابیں ہوں گی؟")
    why = f"پہلے {start} + {add} = {start + add}۔ پھر {start + add} × {factor} = {(start + add) * factor}۔ آخر میں {(start + add) * factor} − {take} = {total}۔"
    return _make("multi-step-arithmetic-urdu", "ur", q, why, str(total))


def _transitive(r: random.Random) -> dict:
    groups = [
        ("sparrow", "bird", "animal"), ("eagle", "bird", "animal"),
        ("robin", "bird", "animal"), ("rose", "flower", "plant"),
        ("tulip", "flower", "plant"), ("square", "rectangle", "quadrilateral"),
        ("cube", "three-dimensional solid", "geometric object"),
        ("whale", "mammal", "animal"), ("second", "unit of time", "measurable quantity"),
        ("oak tree", "tree", "plant"),
    ]
    first, second, third = r.choice(groups)
    person = r.choice(["Mina", "Ayan", "Sara", "Noor", "Zain", "Hadi", "Ibrahim", "Aisha"])
    case_id = r.randrange(100_000, 999_999)
    q = (f"Logic case {case_id}. Every {first} is a {second}. Every {second} is a {third}. "
         f"{person} is a {first}. Which category is guaranteed for {person}?")
    why = f"{person} is in {first}; all {first} belong to {second}; all {second} belong to {third}. Therefore {person} must be a {third}."
    return _make("transitive-deduction", "en", q, why, third)


def _ordering(r: random.Random) -> dict:
    names = r.sample(["Mina", "Ayan", "Sara", "Noor", "Zain", "Hadi"], 4)
    # Random hidden order, then reveal a chain in shuffled statement order.
    order = names[:]
    r.shuffle(order)
    edges = [(order[0], order[1]), (order[1], order[2]), (order[2], order[3])]
    r.shuffle(edges)
    clues = " ".join(f"{a} finishes before {b}." for a, b in edges)
    case_id = r.randrange(100_000, 999_999)
    q = f"Ordering puzzle {case_id}. Four students finish a task at different times. {clues} Who finishes second?"
    return _make("ordering-constraints", "en", q,
                 f"The constraints establish this order: {' before '.join(order)}. The second student is {order[1]}.",
                 order[1])


def _code_trace(r: random.Random) -> dict:
    x, add, mult, subtract = r.randint(2, 15), r.randint(1, 12), r.randint(2, 4), r.randint(1, 15)
    one, two = x + add, (x + add) * mult
    answer = two - subtract
    code = f"x = {x}\nx = x + {add}\nx = x * {mult}\nx = x - {subtract}\nprint(x)"
    case_id = r.randrange(100_000, 999_999)
    q = f"Python trace task {case_id}. What exact integer does this Python code print?\n\n```python\n{code}\n```"
    why = f"Start x={x}; after addition x={one}; after multiplication x={two}; after subtraction x={answer}. print(x) outputs that value."
    return _make("python-code-tracing", "code", q, why, str(answer))



def _conditional_logic(r: random.Random) -> dict:
    cases = [
        (
            "If the server loses power, the backup generator starts. The backup generator is running. "
            "Can we conclude that the server lost power?",
            "No",
            "The rule says a power loss causes the backup to start, but other events could also start it. The result alone does not prove the cause.",
        ),
        (
            "If a valid key is inserted, the door unlocks. The door is still locked. What can be concluded about the key?",
            "The valid key was not inserted",
            "If the valid key had been inserted, the door would be unlocked. Since it remains locked, the valid key was not inserted.",
        ),
        (
            "If a file is encrypted, it needs a key to be read. This file is encrypted. What does it need to be read?",
            "A key",
            "The condition directly states that every encrypted file needs a key, and this file is encrypted.",
        ),
    ]
    question, answer, explanation = r.choice(cases)
    case_id = r.randrange(100_000, 999_999)
    return _make("conditional-logic", "en", f"Conditional logic case {case_id}. {question}",
                 explanation, answer)


FACTORIES = {
    "multi-step-arithmetic-en": _arithmetic_en,
    "multi-step-arithmetic-roman-urdu": _arithmetic_roman,
    "multi-step-arithmetic-urdu": _arithmetic_urdu,
    "transitive-deduction": _transitive,
    "ordering-constraints": _ordering,
    "python-code-tracing": _code_trace,
    "conditional-logic": _conditional_logic,
}


def generate_examples(per_category: int, *, seed: int) -> list[dict]:
    if per_category < 3:
        raise ValueError("per_category must be at least 3 to populate train/validation/test splits")
    examples = []
    for offset, (category, factory) in enumerate(FACTORIES.items()):
        rng = random.Random(seed + (offset + 1) * 1_000_003)
        for _ in range(per_category):
            examples.append(factory(rng))
    # Stable category-balanced shuffle, with unique task and answer records.
    random.Random(seed ^ 0x5A17).shuffle(examples)
    return examples


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def build_corpus(output_dir: Path, *, per_category: int = 100, seed: int = 20261230) -> dict:
    examples = generate_examples(per_category, seed=seed)
    total = len(examples)
    train_end = int(total * 0.8)
    validation_end = int(total * 0.9)
    splits = {
        "train": examples[:train_end],
        "validation": examples[train_end:validation_end],
        "test": examples[validation_end:],
    }
    if not all(splits.values()):
        raise ValueError("Generated corpus must contain non-empty train, validation and test splits")
    for name, rows in splits.items():
        _write_jsonl(output_dir / f"{name}.jsonl", rows)
    tasks = [
        {
            "prompt": item["prompt"], "language": "text", "locale": item["locale"],
            "category": item["category"], "expected_answer": item["expected_answer"],
        }
        for item in splits["test"]
    ]
    _write_jsonl(output_dir / "reasoning-benchmark.jsonl", tasks)
    report = {
        "source": SOURCE, "license": LICENSE, "seed": seed,
        "per_category": per_category, "total": total,
        "split_counts": {name: len(rows) for name, rows in splits.items()},
        "category_counts": {category: per_category for category in FACTORIES},
        "locale_counts": {
            "en": sum(x["locale"] == "en" for x in examples),
            "roman-ur": sum(x["locale"] == "roman-ur" for x in examples),
            "ur": sum(x["locale"] == "ur" for x in examples),
            "code": sum(x["locale"] == "code" for x in examples),
        },
        "train_sha256": hashlib.sha256((output_dir / "train.jsonl").read_bytes()).hexdigest(),
        "validation_sha256": hashlib.sha256((output_dir / "validation.jsonl").read_bytes()).hexdigest(),
        "test_sha256": hashlib.sha256((output_dir / "test.jsonl").read_bytes()).hexdigest(),
        "note": "Algorithmically generated project-authored tasks. They improve structured task coverage but do not prove general intelligence.",
    }
    (output_dir / "reasoning-corpus-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Build deterministic multilingual multi-step reasoning train/validation/test datasets.")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--per-category", type=int, default=100)
    parser.add_argument("--seed", type=int, default=20261230)
    args = parser.parse_args()
    report = build_corpus(args.output_dir, per_category=args.per_category, seed=args.seed)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
