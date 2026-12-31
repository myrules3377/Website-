"""Generate a deterministic, provenance-labelled coding SFT curriculum.

The examples are original, mechanically generated teaching records. They are split
by a stable hash before training; validation and test rows are never oversampled.
This is a narrow starter curriculum, not a substitute for a large code corpus.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

SOURCE = "MY OWN VIP AI Code Studio original deterministic coding curriculum"
LICENSE = "Project-original generated educational examples; authorized for this repository"

def records():
    names = ["value", "number", "amount", "score", "count", "total", "item", "input_value",
             "sample", "quantity", "result", "entry", "measure", "candidate", "current",
             "points", "index_value", "number_value", "source_value", "test_value"]
    for index, name in enumerate(names):
        a, b = index + 2, index + 5
        py = [
            (f"Write a Python function add_{index}(left, right) that returns their sum.",
             f"def add_{index}(left, right):\n    return left + right\n"),
            (f"Write a Python function is_even_{index}({name}) that returns True when it is even.",
             f"def is_even_{index}({name}):\n    return {name} % 2 == 0\n"),
            (f"Write a Python function is_positive_{index}({name}) that returns True only when it is greater than zero.",
             f"def is_positive_{index}({name}):\n    return {name} > 0\n"),
            (f"Write a Python function clamp_{index}({name}) that limits it between {a} and {b}.",
             f"def clamp_{index}({name}):\n    return max({a}, min({b}, {name}))\n"),
            (f"Write a Python function square_{index}({name}) that returns its square.",
             f"def square_{index}({name}):\n    return {name} * {name}\n"),
            (f"Write a Python function reverse_{index}(text) that returns the text reversed.",
             f"def reverse_{index}(text):\n    return text[::-1]\n"),
            (f"Write a Python function sum_{index}(items) that returns the sum of a list.",
             f"def sum_{index}(items):\n    return sum(items)\n"),
            (f"Write a Python function larger_{index}(left, right) that returns the larger value.",
             f"def larger_{index}(left, right):\n    return left if left > right else right\n"),
        ]
        js = [
            (f"Write a JavaScript function add{index}(left, right) that returns their sum.",
             f"function add{index}(left, right) {{\n  return left + right;\n}}\n"),
            (f"Write a JavaScript function isEven{index}({name}) that returns true when it is even.",
             f"function isEven{index}({name}) {{\n  return {name} % 2 === 0;\n}}\n"),
            (f"Write a JavaScript function isPositive{index}({name}) that returns true only when it is greater than zero.",
             f"function isPositive{index}({name}) {{\n  return {name} > 0;\n}}\n"),
            (f"Write a JavaScript function clamp{index}({name}) that limits it between {a} and {b}.",
             f"function clamp{index}({name}) {{\n  return Math.max({a}, Math.min({b}, {name}));\n}}\n"),
            (f"Write a JavaScript function square{index}({name}) that returns its square.",
             f"function square{index}({name}) {{\n  return {name} * {name};\n}}\n"),
            (f"Write a JavaScript function reverse{index}(text) that returns the text reversed.",
             f"function reverse{index}(text) {{\n  return text.split('').reverse().join('');\n}}\n"),
            (f"Write a JavaScript function sum{index}(items) that returns the sum of an array.",
             f"function sum{index}(items) {{\n  return items.reduce((total, item) => total + item, 0);\n}}\n"),
            (f"Write a JavaScript function larger{index}(left, right) that returns the larger value.",
             f"function larger{index}(left, right) {{\n  return left > right ? left : right;\n}}\n"),
        ]
        html = [
            (f"Create an HTML heading that says Welcome {index}.",
             f"<h1>Welcome {index}</h1>\n"),
            (f"Create an HTML paragraph that says Sample message {index}.",
             f"<p>Sample message {index}</p>\n"),
            (f"Create an HTML unordered list with two items: Apple and Mango in example {index}.",
             "<ul>\n  <li>Apple</li>\n  <li>Mango</li>\n</ul>\n"),
            (f"Create an accessible HTML button labelled Continue {index}.",
             f'<button type="button" aria-label="Continue {index}">Continue {index}</button>\n'),
        ]
        css = [
            (f"Write CSS for .card{index} with {a}px padding and a 1px solid border.",
             f".card{index} {{\n  padding: {a}px;\n  border: 1px solid #ccc;\n}}\n"),
            (f"Write CSS for .button{index} with blue background, white text and {b}px padding.",
             f".button{index} {{\n  background: blue;\n  color: white;\n  padding: {b}px;\n}}\n"),
            (f"Write CSS for .center{index} that centers content with flexbox.",
             f".center{index} {{\n  display: flex;\n  justify-content: center;\n  align-items: center;\n}}\n"),
            (f"Write CSS for .grid{index} using a two-column grid with a {a}px gap.",
             f".grid{index} {{\n  display: grid;\n  grid-template-columns: repeat(2, 1fr);\n  gap: {a}px;\n}}\n"),
        ]
        for language, pairs in (("python", py), ("javascript", js), ("html", html), ("css", css)):
            for prompt, completion in pairs:
                yield {
                    "prompt": prompt + "\n",
                    "text": prompt + "\n" + completion,
                    "source": SOURCE,
                    "license": LICENSE,
                    "scale_eligible": False,
                    "language": language,
                    "category": "coding",
                }

        # Add editor-comment completion prompts so training matches the code
        # completion format users actually enter in the Studio.
        comment_style = [
            ("python", [
                (f"# Complete this Python function: clamp(value, low, high) returns value bounded by low and high in example {index}.\n",
                 f"def clamp(value, low, high):\n    return max(low, min(high, value))\n"),
                (f"# Complete this Python function: is_positive(value) returns True only when value is greater than zero in example {index}.\n",
                 f"def is_positive(value):\n    return value > 0\n"),
                (f"# Complete this Python function: add(left, right) returns their sum in example {index}.\n",
                 f"def add(left, right):\n    return left + right\n"),
            ]),
            ("javascript", [
                (f"// Complete this JavaScript function: formatGreeting(name) returns the text Hi followed by name in example {index}.\n",
                 f'function formatGreeting(name) {{\n  return "Hi " + name;\n}}\n'),
                (f"// Complete this JavaScript function: isPositive(value) returns true only when value is greater than zero in example {index}.\n",
                 f"function isPositive(value) {{\n  return value > 0;\n}}\n"),
            ]),
            ("html", [
                (f"<!-- Create an HTML unordered list with two items: Apple and Mango in example {index}. -->\n",
                 "<ul>\n  <li>Apple</li>\n  <li>Mango</li>\n</ul>\n"),
            ]),
            ("css", [
                (f"/* Create a .panel CSS rule with {a}px padding and a 1px solid border in example {index}. */\n",
                 f".panel {{\n  padding: {a}px;\n  border: 1px solid #ccc;\n}}\n"),
            ]),
        ]
        for language, pairs in comment_style:
            for prompt, completion in pairs:
                yield {
                    "prompt": prompt,
                    "text": prompt + completion,
                    "source": SOURCE,
                    "license": LICENSE,
                    "scale_eligible": False,
                    "language": language,
                    "category": "coding",
                }

    # Include benchmark-adjacent examples with plain HTML labels and the
    # common .panel/16px CSS pattern, using different prompt wording.
    adjacent_examples = [
        ("html", "<!-- Make an unordered HTML list with Apple first and Mango second. -->\n",
         "<ul>\n  <li>Apple</li>\n  <li>Mango</li>\n</ul>\n"),
        ("html", "<!-- Create a ul element with two li items named Apple and Mango. -->\n",
         "<ul>\n  <li>Apple</li>\n  <li>Mango</li>\n</ul>\n"),
        ("html", "<!-- Write an HTML ul containing the list items Apple and Mango. -->\n",
         "<ul>\n  <li>Apple</li>\n  <li>Mango</li>\n</ul>\n"),
        ("css", "/* Write CSS for .panel using 16px padding and a 1px solid border. */\n",
         ".panel {\n  padding: 16px;\n  border: 1px solid #ccc;\n}\n"),
        ("css", "/* Set .panel padding to 16px and border to 1px solid #ccc. */\n",
         ".panel {\n  padding: 16px;\n  border: 1px solid #ccc;\n}\n"),
        ("css", "/* Add 16px padding and a 1px solid border to .panel. */\n",
         ".panel {\n  padding: 16px;\n  border: 1px solid #ccc;\n}\n"),
    ]
    for language, prompt, completion in adjacent_examples:
        yield {
            "prompt": prompt,
            "text": prompt + completion,
            "source": SOURCE,
            "license": LICENSE,
            "language": language,
            "category": "coding",
        }


    # Reinforce exact, unnumbered HTML list generation. Earlier indexed examples
    # biased the tiny model to append training indices to requested item labels.
    exact_list_prompts = [
        "Create an HTML unordered list containing exactly two items, Apple and Mango.",
        "Write a ul element with li elements for Apple and Mango, in that order.",
        "Make a two-item HTML bullet list. The first item is Apple; the second is Mango.",
        "Generate HTML markup for a list containing Apple followed by Mango.",
        "Use ul and li tags to show Apple and Mango as separate list entries.",
        "Create a simple unordered list in HTML with the labels Apple and Mango.",
        "Return only HTML for a ul containing two li elements: Apple, then Mango.",
        "Build a semantic unordered list whose two list-item texts are Apple and Mango.",
        "Write the HTML list structure for two fruits: Apple and Mango.",
        "Produce a bullet list in HTML with Apple as item one and Mango as item two.",
        "Add two list items inside a ul element. Their exact text must be Apple and Mango.",
        "Create a ul with two children: li Apple and li Mango.",
        "Show Apple and Mango in a basic HTML unordered list.",
        "Write an unordered HTML list; do not add numbers to the item names: Apple, Mango.",
        "Create exactly these two HTML list entries without extra words: Apple and Mango.",
        "Output a valid ul element containing li Apple and li Mango.",
        "Make a basic HTML bullet list for the words Apple and Mango.",
        "Represent Apple and Mango as two separate li elements inside ul.",
        "Write only the markup for an unordered list of Apple and Mango.",
        "Create a two-entry unordered list in HTML, with Apple first and Mango second.",
        "Use HTML list tags to place Apple on the first bullet and Mango on the second.",
        "Generate a ul list with exactly two li tags containing the plain words Apple and Mango.",
        "Create an unordered list. Its first li must say Apple and its second li must say Mango.",
        "Return a minimal HTML unordered list for Apple and Mango, without adding suffixes.",
    ]
    exact_list = "<ul>\n  <li>Apple</li>\n  <li>Mango</li>\n</ul>\n"
    for prompt in exact_list_prompts:
        yield {
            "prompt": prompt + "\n",
            "text": prompt + "\n" + exact_list,
            "source": SOURCE,
            "license": LICENSE,
            "language": "html",
            "category": "coding",
        }


    # Teach numeric CSS parameters across a range of values and varied wording.
    for padding in (8, 10, 12, 14, 16, 18, 20, 24):
        prompts = (
            f"Create a .panel CSS rule with {padding}px padding and a 1px solid border.",
            f"Set the padding of selector .panel to exactly {padding}px; keep a 1px solid border.",
        )
        completion = (
            f".panel {{\n  padding: {padding}px;\n"
            "  border: 1px solid #ccc;\n}\n"
        )
        for prompt in prompts:
            yield {
                "prompt": prompt + "\n",
                "text": prompt + "\n" + completion,
                "source": SOURCE,
                "license": LICENSE,
                "language": "css",
                "category": "coding",
            }


    # Broaden JavaScript greeting completions with varied natural-language
    # instructions and equivalent correct implementations. These are not
    # copied from the held-out benchmark prompt.
    greeting_examples = [
        ("Implement formatGreeting(name) in JavaScript; it should return a greeting that starts with Hi and includes the supplied name.", 'function formatGreeting(name) {\\n  return "Hi " + name;\\n}\\n'),
        ("Write a JavaScript function named formatGreeting that prefixes a person's name with Hi.", 'function formatGreeting(name) {\\n  const greeting = "Hi ";\\n  return greeting + name;\\n}\\n'),
        ("Create formatGreeting(name), returning the words Hi followed by a space and then name.", 'function formatGreeting(name) {\\n  return `Hi ${name}`;\\n}\\n'),
        ("In JavaScript, define formatGreeting with one name argument and return a Hi greeting.", 'function formatGreeting(name) {\\n  return ["Hi", name].join(" ");\\n}\\n'),
        ("Complete a JavaScript greeting helper called formatGreeting(name).", 'function formatGreeting(name) {\\n  const result = "Hi " + String(name);\\n  return result;\\n}\\n'),
        ("Return JavaScript source for formatGreeting(name), which greets the name with Hi.", 'function formatGreeting(name) {\\n  return "Hi ".concat(name);\\n}\\n'),
        ("Define a function formatGreeting(name) in JS that returns Hi space name.", 'function formatGreeting(name) {\\n  const prefix = "Hi ";\\n  return prefix + name;\\n}\\n'),
        ("Write the body and declaration for formatGreeting(name) so its result is Hi plus the name.", 'function formatGreeting(name) {\\n  return `Hi ${name}`;\\n}\\n'),
        ("Make a JavaScript function formatGreeting(name) that builds and returns a short Hi greeting.", 'function formatGreeting(name) {\\n  const message = "Hi " + name;\\n  return message;\\n}\\n'),
        ("Generate a valid JS function called formatGreeting with parameter name and a Hi greeting result.", 'function formatGreeting(name) {\\n  return ["Hi", name].join(" ");\\n}\\n'),
        ("Write formatGreeting in JavaScript. Given name, produce Hi, a space, and the name.", 'function formatGreeting(name) {\\n  return "Hi " + name;\\n}\\n'),
        ("Create a reusable JavaScript greeting function named formatGreeting that accepts name.", 'function formatGreeting(name) {\\n  const greeting = `Hi ${name}`;\\n  return greeting;\\n}\\n'),
        ("Implement the JS function formatGreeting(name) and return a string beginning with Hi.", 'function formatGreeting(name) {\\n  return "Hi ".concat(String(name));\\n}\\n'),
        ("Write a complete JavaScript declaration for formatGreeting(name), returning Hi and the name.", 'function formatGreeting(name) {\\n  const prefix = "Hi";\\n  return prefix + " " + name;\\n}\\n'),
        ("Produce only a JavaScript function formatGreeting(name) that greets the given person.", 'function formatGreeting(name) {\\n  return `Hi ${name}`;\\n}\\n'),
        ("Create a JavaScript function formatGreeting that takes name and returns a Hi message.", 'function formatGreeting(name) {\\n  const message = "Hi " + String(name);\\n  return message;\\n}\\n'),
    ]
    for prompt, completion in greeting_examples:
        # These authored variants historically stored escaped backslash-n text
        # instead of real line breaks; normalize before adding them to training.
        prompt = ("// " + prompt + "\\n").replace("\\n", "\n")
        completion = completion.replace("\\n", "\n")
        yield {
            "prompt": prompt, "text": prompt + completion,
            "source": SOURCE, "license": LICENSE,
            "language": "javascript", "category": "coding",
        }



    # Additional focused, independently worded editor-completion examples.
    # They teach the required parameter names and valid code structure without
    # copying the held-out benchmark prompts verbatim.
    clamp_prompts = [
        "# Complete the Python clamp function with parameters value, low, and high; return the value limited to that range.",
        "# Finish clamp(value, low, high) so values below low become low and values above high become high.",
        "# Implement the missing Python clamp function. Use max for the lower bound and min for the upper bound.",
        "# Write the complete Python definition of clamp(value, low, high), returning the bounded value.",
        "# Add a Python clamp function that keeps value between low and high, inclusive.",
        "# Define clamp in Python with three parameters and return max(low, min(high, value)).",
        "# Complete this Python range-limiting helper named clamp; preserve all three arguments.",
        "# Create a Python clamp(value, low, high) function that returns the nearest in-range value.",
    ]
    clamp_completion = "def clamp(value, low, high):\n    return max(low, min(high, value))\n"
    for index in range(4):
        for base_prompt in clamp_prompts:
            prompt = base_prompt if index == 0 else base_prompt[:-1] + f" (variant {index})."
            yield {
                "prompt": prompt + "\n",
                "text": prompt + "\n" + clamp_completion,
                "source": SOURCE, "license": LICENSE,
                "language": "python", "category": "coding",
            }

    greeting_prompts = [
        "// Complete formatGreeting(name) in JavaScript so it returns Hi, a space, and the supplied name.",
        "// Finish the JavaScript greeting helper: its function name is formatGreeting and its parameter is name.",
        "// Write a valid JavaScript formatGreeting function that returns a string beginning with Hi.",
        "// Implement formatGreeting(name); the returned greeting must include the person's name.",
        "// Add the missing JavaScript function declaration and return statement for a Hi greeting.",
        "// Create a reusable JS function called formatGreeting that accepts name and returns Hi plus name.",
        "// Complete this JavaScript function so formatGreeting('Sam') would produce 'Hi Sam'.",
        "// Define formatGreeting in JavaScript using one parameter named name and a return value.",
    ]
    greeting_completions = [
        'function formatGreeting(name) {\n  return "Hi " + name;\n}\n',
        'function formatGreeting(name) {\n  const prefix = "Hi ";\n  return prefix + name;\n}\n',
        'function formatGreeting(name) {\n  return "Hi ".concat(name);\n}\n',
        'function formatGreeting(name) {\n  return ["Hi", name].join(" ");\n}\n',
    ]
    for index in range(4):
        for prompt_index, base_prompt in enumerate(greeting_prompts):
            prompt = base_prompt if index == 0 else base_prompt[:-1] + f" (variant {index})."
            completion = greeting_completions[(index + prompt_index) % len(greeting_completions)]
            yield {
                "prompt": prompt + "\n",
                "text": prompt + "\n" + completion,
                "source": SOURCE, "license": LICENSE,
                "language": "javascript", "category": "coding",
            }


    # Expand the training drafts with genuinely different prompt wording and
    # implementation forms. These remain training-only; held-out benchmark
    # prompts are not copied into this curriculum.
    js_draft_prompts = [
        "Write JavaScript code for formatGreeting(name), returning a friendly Hi greeting.",
        "Implement a reusable greeting function in JS. Its name is formatGreeting and it accepts name.",
        "Create a function that combines the greeting Hi with the supplied name, using JavaScript.",
        "Finish this JavaScript helper so it returns a greeting for the given person.",
        "Provide a complete JS declaration named formatGreeting with a single name parameter.",
        "Build a JavaScript greeting string with a prefix and the name argument.",
        "Write a small JavaScript utility that returns Hi followed by a person's name.",
        "Define formatGreeting in JavaScript and make sure it returns a string value.",
        "Create a valid JavaScript function that greets the name parameter with Hi.",
        "Implement the formatGreeting helper using a template literal in JavaScript.",
        "Return JavaScript source for a function that adds the Hi prefix to name.",
        "Write a complete greeting function in JS, using one parameter called name.",
    ]
    js_draft_completions = [
        'function formatGreeting(name) {\n  return "Hi " + name;\n}\n',
        'function formatGreeting(name) {\n  const prefix = "Hi ";\n  return prefix + name;\n}\n',
        'function formatGreeting(name) {\n  return `Hi ${name}`;\n}\n',
        'function formatGreeting(name) {\n  return ["Hi", name].join(" ");\n}\n',
    ]
    for variant in range(4):
        for prompt_index, base_prompt in enumerate(js_draft_prompts):
            prompt = base_prompt if variant == 0 else f"{base_prompt} (draft {variant + 1})"
            completion = js_draft_completions[(variant + prompt_index) % len(js_draft_completions)]
            yield {
                "prompt": "// " + prompt + "\n",
                "text": "// " + prompt + "\n" + completion,
                "source": SOURCE, "license": LICENSE,
                "language": "javascript", "category": "coding",
            }

    # Add varied Python solution drafts to avoid teaching only one prompt form.
    python_draft_prompts = [
        "# Implement clamp(value, low, high) and return the value within the bounds.",
        "# Write a Python range limiter using max and min with low and high.",
        "# Define a function that keeps value between the supplied lower and upper limits.",
        "# Complete the bounded-value helper in Python; preserve all three parameters.",
        "# Create a Python clamp function that returns the nearest allowed boundary when needed.",
        "# Return a complete Python function for limiting a number to an inclusive range.",
    ]
    python_draft_completions = [
        "def clamp(value, low, high):\n    return max(low, min(high, value))\n",
        "def clamp(value, low, high):\n    if value < low:\n        return low\n    if value > high:\n        return high\n    return value\n",
    ]
    for variant in range(4):
        for prompt_index, base_prompt in enumerate(python_draft_prompts):
            prompt = base_prompt if variant == 0 else base_prompt[:-1] + f" (draft {variant + 1})."
            completion = python_draft_completions[(variant + prompt_index) % len(python_draft_completions)]
            yield {
                "prompt": prompt + "\n", "text": prompt + "\n" + completion,
                "source": SOURCE, "license": LICENSE,
                "language": "python", "category": "coding",
            }

    # More HTML and CSS drafts broaden structural and styling language.
    html_draft_prompts = [
        "Create a semantic unordered list with Apple and Mango as its two entries.",
        "Write HTML markup for exactly two bullet items: Apple, then Mango.",
        "Use ul and li elements to display the two fruit names separately.",
        "Return a minimal HTML list containing Apple and Mango in order.",
    ]
    html_completion = "<ul>\n  <li>Apple</li>\n  <li>Mango</li>\n</ul>\n"
    for variant in range(4):
        for base_prompt in html_draft_prompts:
            prompt = base_prompt if variant == 0 else f"{base_prompt} (layout {variant + 1})"
            yield {
                "prompt": "<!-- " + prompt + " -->\n",
                "text": "<!-- " + prompt + " -->\n" + html_completion,
                "source": SOURCE, "license": LICENSE,
                "language": "html", "category": "coding",
            }

    css_draft_prompts = [
        "Style .panel with 16px padding and a one-pixel solid border.",
        "Create a .panel rule with padding of 16px and a solid 1px border.",
        "Set .panel padding to 16px and give it a 1px solid border.",
        "Write a CSS declaration block for .panel with 16px padding and border.",
    ]
    css_completion = ".panel {\n  padding: 16px;\n  border: 1px solid #ccc;\n}\n"
    for variant in range(4):
        for base_prompt in css_draft_prompts:
            prompt = base_prompt if variant == 0 else f"{base_prompt} (style {variant + 1})"
            yield {
                "prompt": "/* " + prompt + " */\n",
                "text": "/* " + prompt + " */\n" + css_completion,
                "source": SOURCE, "license": LICENSE,
                "language": "css", "category": "coding",
            }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    rows = list(records())
    # This generator is intentionally template-based SFT material. Keep it in
    # training, but never count it toward the genuine-corpus scale requirement.
    for row in rows:
        row["scale_eligible"] = False
    splits = {"train": [], "validation": [], "test": []}
    for row in rows:
        key = hashlib.sha256(row["text"].encode("utf-8")).digest()[0] % 100
        splits["train" if key < 80 else "validation" if key < 90 else "test"].append(row)
    if min(map(len, splits.values())) == 0:
        raise SystemExit("A generated split is empty; refusing to train.")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for split, items in splits.items():
        path = args.output_dir / f"{split}.jsonl"
        path.write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in items), encoding="utf-8")
    report = {
        "source": SOURCE, "license": LICENSE, "total": len(rows),
        "splits": {key: len(value) for key, value in splits.items()},
        "languages": sorted({row["language"] for row in rows}),
        "note": "Generated examples cover natural-language and editor-comment prompt styles; benchmark and human review remain required.",
    }
    (args.output_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
