"""Hand-authored, offline reasoning examples with varied problem archetypes."""
from __future__ import annotations
import hashlib, json
from pathlib import Path

SOURCE = "MY OWN VIP AI CODE STUDIO hand-authored reasoning expansion"
LICENSE = "CC0-1.0"

BANK = {
"multi-step-arithmetic-en": [
("A library has 84 books. It lends 19, receives 27, then places the remaining books equally on 4 shelves. How many books per shelf?", "84 - 19 = 65; 65 + 27 = 92; 92 / 4 = 23.", "23"),
("A water tank contains 360 litres. One fifth is used, then 48 litres are added. How much water is present?", "One fifth of 360 is 72. Remaining: 360 - 72 = 288. Added: 288 + 48 = 336.", "336 litres"),
("A bus travels 150 km in 3 hours, then 80 km in 2 hours. What is its average speed over the whole journey?", "Total distance is 150 + 80 = 230 km. Total time is 3 + 2 = 5 hours. Average speed = 230 / 5 = 46 km/h.", "46 km/h"),
("A shop gives a 10% discount on an item priced at 800, then adds a fixed delivery fee of 35. What is the final amount?", "Discount is 0.10 * 800 = 80. Discounted price is 720. Add delivery: 720 + 35 = 755.", "755"),
("A class has 32 students. Three quarters attend a trip; of those, 5 leave early. How many remain on the trip?", "Three quarters of 32 is 24. Five leave, so 24 - 5 = 19 remain.", "19"),
],
"multi-step-arithmetic-roman-urdu": [
("Aik dukaan mein 125 pencils hain. 38 bik jati hain aur 4 dabbon mein barabar pencils rakhi jati hain. Har dabbe mein kitni pencils hongi?", "125 - 38 = 87. 87 ko 4 se divide karne par 21 remainder 3 aata hai; is liye barabar poore pencils ke dabbe mumkin nahi.", "21 pencils per box, 3 baqi"),
("Sara ke paas 450 rupay thay. Us ne 125 kharch kiye aur 3 dostoon se 40 rupay har aik wapas mile. Ab kitne rupay hain?", "450 - 125 = 325. Wapsi 3 * 40 = 120. Total 325 + 120 = 445.", "445 rupay"),
("Aik train 2 ghantay mein 96 km chalti hai. Isi raftaar se 5 ghantay mein kitna safar karegi?", "Raftaar 96 / 2 = 48 km per hour. 5 ghantay ka safar 48 * 5 = 240 km.", "240 km"),
("Mobile package 600 rupay ka hai. 15% tax add hota hai. Kul qeemat kya hogi?", "Tax 600 * 0.15 = 90 rupay. Kul 600 + 90 = 690 rupay.", "690 rupay"),
("Ek class mein 28 students hain. Aadhe cricket khelte hain aur un mein se 6 football bhi khelte hain. Sirf cricket khelne walay kitne hain?", "Aadha 28 ka 14 hai. Sirf cricket walay = 14 - 6 = 8.", "8 students"),
],
"multi-step-arithmetic-urdu": [
("ایک دکان میں 240 انڈے ہیں۔ 36 انڈے فروخت ہوئے اور 24 نئے انڈے آئے۔ اب 6 ٹرے میں برابر رکھیں تو ہر ٹرے میں کتنے ہوں گے؟", "240 - 36 = 204؛ 204 + 24 = 228؛ 228 ÷ 6 = 38۔", "38"),
("ایک طالب علم نے 5 دن روزانہ 18 صفحات پڑھے، پھر مزید 27 صفحات پڑھے۔ کل کتنے صفحات پڑھے؟", "5 × 18 = 90؛ 90 + 27 = 117۔", "117 صفحات"),
("ایک گاڑی 180 کلومیٹر کا سفر 3 گھنٹے میں کرتی ہے۔ اسی رفتار سے 4 گھنٹے میں کتنا فاصلہ طے کرے گی؟", "رفتار 180 ÷ 3 = 60 کلومیٹر فی گھنٹہ؛ 60 × 4 = 240۔", "240 کلومیٹر"),
("800 روپے کی چیز پر 12.5 فیصد رعایت ہے۔ رعایت کے بعد قیمت کیا ہوگی؟", "12.5 فیصد 800 کا 100 ہے؛ 800 - 100 = 700۔", "700 روپے"),
("ایک پانی کے ڈرم میں 500 لیٹر ہیں۔ 30 فیصد استعمال ہوگیا اور پھر 45 لیٹر ڈالے گئے۔ اب کتنا پانی ہے؟", "استعمال 500 × 0.30 = 150؛ باقی 350؛ پھر 350 + 45 = 395۔", "395 لیٹر"),
],
"transitive-deduction": [
("Every oak is a tree. Every tree is a plant. Is every oak guaranteed to be a plant?", "Oak belongs to tree, and tree belongs to plant. By transitivity, every oak is a plant.", "Yes"),
("All encrypted archives require a passphrase. File Q is an encrypted archive. What is guaranteed?", "The universal rule applies to every encrypted archive; Q is one, so Q requires a passphrase.", "File Q requires a passphrase"),
("Every red badge grants library access. Some library users are visitors. Can we conclude that every visitor has a red badge?", "The rule only maps red badges to access. It does not say all users or visitors have red badges; the converse is unsupported.", "No"),
("All devices in Room A are offline. Printer P is in Room A. What follows about Printer P?", "P is a device in Room A, and all such devices are offline.", "Printer P is offline"),
("Every square is a rectangle, but not every rectangle is a square. A shape is known only to be a rectangle. Is it necessarily a square?", "The implication goes from square to rectangle, not in reverse. Rectangle status alone is insufficient.", "No"),
],
"ordering-constraints": [
("A finishes before B; B finishes before C; D finishes after C. Who is third?", "The constraints form A < B < C < D.", "C"),
("Four tasks W, X, Y, Z have rules W before Y, X before Y, and Y before Z. Is the order of W and X uniquely determined?", "Both W and X must precede Y, but no rule orders W against X. Multiple valid orders exist.", "No"),
("N is before P. R is after P. Q is before N. Give the only order of these four items.", "Q < N < P < R is forced by the chain.", "Q, N, P, R"),
("A is before C and B is before C. D is after C. Which item must be last?", "Both A and B precede C, and D follows C; therefore D is last.", "D"),
("Three jobs have distinct finish positions. J is before K, and K is before L. Which job is in the middle?", "The chain is J < K < L.", "K"),
],
"python-code-tracing": [
("What is printed?\nvalues = [2, 4, 6]\nvalues[1] += values[0]\nprint(values)", "values[1] becomes 4 + 2 = 6, so the list is [2, 6, 6].", "[2, 6, 6]"),
("What is printed?\nx = 3\nfor n in [2, 5, 1]:\n    x += n\nprint(x)", "Start at 3; add 2 gives 5, add 5 gives 10, add 1 gives 11.", "11"),
("What is printed?\ndef f(a):\n    return a * 2\nprint(f(3) + f(4))", "f(3) is 6 and f(4) is 8; their sum is 14.", "14"),
("What is printed?\nitems = ['a', 'b']\nother = items\nother.append('c')\nprint(len(items))", "Both names refer to the same list. Appending through other changes items too; its length is 3.", "3"),
("What is printed?\nfor n in range(5):\n    if n == 3:\n        break\nprint(n)", "The loop stops when n reaches 3, so the final value of n is 3.", "3"),
],
"conditional-logic": [
("If a number is divisible by 4, it is even. Number N is not even. What follows?", "By contraposition, if N were divisible by 4 it would be even. Since it is not even, it is not divisible by 4.", "N is not divisible by 4"),
("If the alarm is armed and the door opens, an alert is sent. The door opened but no alert was sent. What can be concluded?", "The conjunction of armed and door-open would imply an alert. Since there was no alert, at least one condition was false; we cannot identify which one.", "The alarm was not armed, or the door did not open under the rule's conditions"),
("All approved requests are logged. Request R is logged. Must R be approved?", "Logging is a consequence of approval, but other requests may also be logged. The converse is invalid.", "No"),
("If the sensor detects smoke, the warning light turns on. The warning light is off. What follows assuming the rule is reliable?", "The contrapositive says if the light is off, the sensor did not detect smoke.", "The sensor did not detect smoke"),
("A user can export only if they are authenticated. The user is not authenticated. Can they export?", "Authentication is a necessary condition for export. Without it, export is not permitted.", "No"),
],
}

def build_seed_bank() -> list[dict]:
    rows = []
    for category, cases in BANK.items():
        for index, (question, explanation, answer) in enumerate(cases):
            canonical = "\n".join((category, question, explanation, answer))
            task_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            prompt = f"Skill: {category}. Solve the task and justify the answer.\n{question}"
            rows.append({
                "task_id": task_id, "prompt": prompt,
                "text": f"Category: {category}\nPrompt: {prompt}\nReasoning: {explanation}\nFinal answer: {answer}",
                "expected_answer": answer, "explanation": explanation,
                "category": category, "locale": ("roman-ur" if "roman-urdu" in category else "ur" if category.endswith("-urdu") else "en"),
                "language": ("roman-ur" if "roman-urdu" in category else "ur" if category.endswith("-urdu") else "en"),
                "source": SOURCE, "license": LICENSE,
                "source_type": "project-authored-synthetic",
                "generator_version": "1.0.0-reasoning-expansion",
            })
    if len({row["task_id"] for row in rows}) != len(rows):
        raise ValueError("Duplicate reasoning seed task IDs")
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
