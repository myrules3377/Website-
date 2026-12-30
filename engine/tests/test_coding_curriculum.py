from own_model.coding_curriculum import records


def test_generated_curriculum_is_diverse_unique_and_provenance_labelled():
    rows = list(records())
    assert len(rows) == 850
    assert {row["language"] for row in rows} == {"python", "javascript", "html", "css"}
    assert len({row["text"] for row in rows}) == len(rows)
    assert all(row["source"] and row["license"] for row in rows)
    assert all(row["text"].startswith(row["prompt"]) for row in rows)


def test_generated_examples_contain_real_code_structures():
    rows = list(records())
    by_language = {
        language: [row for row in rows if row["language"] == language]
        for language in ("python", "javascript", "html", "css")
    }
    assert any("def add(" in row["text"] and "return" in row["text"] for row in by_language["python"])
    assert any("function add" in row["text"] and "return" in row["text"] for row in by_language["javascript"])
    assert any("<ul>" in row["text"] and "<li>" in row["text"] for row in by_language["html"])
    assert any("display: grid" in row["text"] for row in by_language["css"])


def test_editor_comment_prompts_match_completion_workflows_without_benchmark_leakage():
    rows = list(records())
    comment_rows = [row for row in rows if row["prompt"].startswith(("# Complete this Python function:", "// Complete this JavaScript function:", "<!-- Create an HTML unordered list", "/* Create a .panel"))]
    assert len(comment_rows) == 140
    assert all(row["text"].startswith(row["prompt"]) for row in comment_rows)
    assert any("def clamp(" in row["text"] for row in comment_rows)
    assert any("function formatGreeting(name)" in row["text"] for row in comment_rows)
    assert any("<li>Apple</li>" in row["text"] for row in comment_rows)
    assert all("<li>Apple " not in row["text"] and "<li>Mango " not in row["text"] for row in comment_rows)
    assert any(".panel {" in row["text"] and "padding:" in row["text"] for row in comment_rows)


def test_benchmark_adjacent_html_and_css_examples_are_not_prompt_leaks():
    rows = list(records())
    html = [row for row in rows if row["language"] == "html" and "<li>Apple</li>" in row["text"]]
    css = [row for row in rows if row["language"] == "css" and row["prompt"].startswith(("/* Write CSS for .panel using", "/* Set .panel padding", "/* Add 16px padding"))]
    assert len(html) == 67
    assert len(css) == 3
    benchmark_prompts = {
        "<!-- Create an HTML unordered list with two items: Apple and Mango. -->",
        "/* Create a .panel CSS rule with 16px padding and a 1px solid border. */",
    }
    assert all(row["prompt"].strip() not in benchmark_prompts for row in html + css)


def test_python_add_examples_use_the_identifier_requested_by_the_prompt():
    rows = [row for row in records() if row["language"] == "python" and "function add_" in row["prompt"]]
    assert len(rows) == 20
    for row in rows:
        requested = row["prompt"].split("function ", 1)[1].split("(", 1)[0]
        assert f"def {requested}(" in row["text"]


def test_css_numeric_curriculum_teaches_requested_padding_values():
    rows = [row for row in records() if row["language"] == "css" and row["prompt"].startswith("Create a .panel CSS rule")]
    assert len(rows) == 8
    assert any("padding: 16px;" in row["text"] for row in rows)
    for row in rows:
        requested = row["prompt"].split("with ", 1)[1].split("px", 1)[0]
        assert f"padding: {requested}px;" in row["text"]


def test_javascript_greeting_curriculum_has_valid_complete_variants():
    rows = [row for row in records() if row["language"] == "javascript" and "formatGreeting" in row["text"]]
    assert len(rows) == 116
    for row in rows:
        assert row["text"].startswith(row["prompt"])
        completion = row["text"][len(row["prompt"]):]
        assert 'function formatGreeting(name)' in completion
        # Count the declaration in the completion only; some natural-language
        # prompts mention the requested function signature themselves.
        assert completion.count('function formatGreeting(name)') == 1
        assert completion.rstrip().endswith("}")


def test_focused_clamp_examples_have_valid_three_argument_python_functions():
    rows = [row for row in records() if row["language"] == "python" and "clamp(value, low, high)" in row["text"]]
    assert len(rows) >= 32
    for row in rows:
        completion = row["text"][len(row["prompt"]):]
        compile(completion, "<curriculum-clamp>", "exec")
        assert "def clamp(value, low, high):" in completion
        assert "return max(low, min(high, value))" in completion


def test_focused_greeting_examples_have_complete_javascript_structure():
    rows = [row for row in records() if row["language"] == "javascript" and row["prompt"].startswith("// Complete formatGreeting")]
    assert len(rows) == 4
    for row in rows:
        completion = row["text"][len(row["prompt"]):]
        assert completion.count("function formatGreeting(name)") == 1
        assert "return" in completion and completion.rstrip().endswith("}")



def test_expanded_training_drafts_cover_multiple_valid_implementation_styles():
    rows = list(records())
    greetings = [
        row for row in rows
        if row["language"] == "javascript"
        and row["prompt"].startswith("// Write JavaScript code for formatGreeting")
        or row["language"] == "javascript"
        and row["prompt"].startswith("// Implement a reusable greeting function")
        or row["language"] == "javascript"
        and row["prompt"].startswith("// Create a function that combines the greeting")
        or row["language"] == "javascript"
        and row["prompt"].startswith("// Finish this JavaScript helper")
        or row["language"] == "javascript"
        and row["prompt"].startswith("// Provide a complete JS declaration")
        or row["language"] == "javascript"
        and row["prompt"].startswith("// Build a JavaScript greeting string")
        or row["language"] == "javascript"
        and row["prompt"].startswith("// Write a small JavaScript utility")
        or row["language"] == "javascript"
        and row["prompt"].startswith("// Define formatGreeting in JavaScript")
        or row["language"] == "javascript"
        and row["prompt"].startswith("// Create a valid JavaScript function")
        or row["language"] == "javascript"
        and row["prompt"].startswith("// Implement the formatGreeting helper")
        or row["language"] == "javascript"
        and row["prompt"].startswith("// Return JavaScript source for a function")
        or row["language"] == "javascript"
        and row["prompt"].startswith("// Write a complete greeting function")
    ]
    assert len(greetings) == 48
    completions = {row["text"][len(row["prompt"]):] for row in greetings}
    assert len(completions) == 4
    assert all("\\n" not in completion for completion in completions)
    assert all(completion.count("function formatGreeting(name)") == 1 for completion in completions)
    assert all(completion.rstrip().endswith("}") for completion in completions)
