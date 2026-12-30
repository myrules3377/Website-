from own_model.reasoning_curriculum import generate_examples
from own_model.reasoning_tools import solve_structured_reasoning


def test_structured_reasoning_tools_solve_all_generated_curriculum_task_types():
    examples = generate_examples(20, seed=87531)
    assert len(examples) == 140
    failures = []
    categories = set()
    for item in examples:
        solved = solve_structured_reasoning(item['prompt'])
        if solved is None or solved['answer'] != item['expected_answer']:
            failures.append({'category': item['category'], 'expected': item['expected_answer'],
                             'actual': None if solved is None else solved['answer'],
                             'prompt': item['prompt']})
        else:
            categories.add(solved['category'])
            assert solved['verified'] is True
            assert solved['method'] == 'deterministic-local-reasoning-tool'
            assert 'Final answer:' in solved['output']
    assert failures == []
    assert len(categories) == 7


def test_structured_reasoning_returns_none_for_unrecognized_general_question():
    assert solve_structured_reasoning('Explain why the sky changes colour at sunset.') is None


def test_arithmetic_solver_does_not_execute_or_accept_arbitrary_python():
    result = solve_structured_reasoning(
        'Python trace task 99. What exact integer does this Python code print?\n'
        '```python\nimport os\nos.system(\'echo unsafe\')\n```'
    )
    assert result is None


def test_conditional_logic_tool_does_not_assume_converse():
    result = solve_structured_reasoning(
        'If the server loses power, the backup generator starts. '
        'The backup generator is running. Can we conclude that the server lost power?'
    )
    assert result['answer'] == 'No'
    assert result['verified'] is True


def test_reasoning_tool_benchmark_reports_exact_heldout_coverage(tmp_path):
    from own_model.reasoning_curriculum import build_corpus
    from own_model.benchmark_reasoning_tools import evaluate_tasks, load_tasks
    output = tmp_path / "reasoning"
    build_corpus(output, per_category=100, seed=20261231)
    report = evaluate_tasks(load_tasks(output / "reasoning-benchmark.jsonl"))
    assert report["task_count"] == 70
    assert report["supported"] == 70
    assert report["unsupported"] == 0
    assert report["exact_answers"] == 70
    assert report["wrong_supported_answers"] == 0
    assert report["tool_coverage"] == 1.0
    assert report["exact_accuracy_over_all_tasks"] == 1.0
    assert len(report["by_category"]) == 7


def test_explicit_math_expression_solver_respects_precedence_and_parentheses():
    result = solve_structured_reasoning("What is (17 + 25) * 2 - 5?")
    assert result is not None
    assert result["category"] == "arithmetic-expression"
    assert result["answer"] == "79"
    assert result["verified"] is True


def test_explicit_math_expression_supports_exact_fraction_answers():
    result = solve_structured_reasoning("Calculate 1 / 3.")
    assert result is not None
    assert result["answer"] == "1/3"


def test_explicit_math_parser_refuses_code_and_unsupported_operators():
    assert solve_structured_reasoning("What is __import__('os').system('id')?") is None
    assert solve_structured_reasoning("What is 2 ** 16?") is None
    assert solve_structured_reasoning("What is 10 / 0?") is None


def test_transitive_deduction_refuses_mismatched_individual_or_query():
    assert solve_structured_reasoning(
        "Every sparrow is a bird. Every bird is an animal. "
        "Mina is a whale. Which category is guaranteed for Mina?"
    ) is None
    assert solve_structured_reasoning(
        "Every sparrow is a bird. Every bird is an animal. "
        "Mina is a sparrow. Which category is guaranteed for Sara?"
    ) is None
    assert solve_structured_reasoning(
        "Every sparrow is a bird. Every fish is a whale. "
        "Mina is a sparrow. Which category is guaranteed for Mina?"
    ) is None


def test_explicit_arithmetic_supports_roman_urdu_and_urdu_prefixes():
    roman = solve_structured_reasoning("Hisab karo: (18 + 6) * 3 - 4")
    urdu = solve_structured_reasoning("حساب کریں: (18 + 6) * 3 - 4")
    assert roman is not None and roman["answer"] == "68"
    assert urdu is not None and urdu["answer"] == "68"


def test_explicit_arithmetic_rejects_non_arithmetic_code_injection():
    result = solve_structured_reasoning("calculate: __import__('os').system('echo unsafe')")
    assert result is None


def test_transitive_deduction_accepts_a_and_an_articles():
    a_case = solve_structured_reasoning(
        "Every cedar is a tree. Every tree is a plant. Noor is a cedar. "
        "Which category is guaranteed for Noor?"
    )
    an_case = solve_structured_reasoning(
        "Every violinist is a musician. Every musician is an artist. Amina is a violinist. "
        "Which category is guaranteed for Amina?"
    )
    assert a_case is not None and a_case["answer"] == "plant"
    assert an_case is not None and an_case["answer"] == "artist"


def test_sequential_word_problem_solver_handles_english_and_roman_urdu():
    english = solve_structured_reasoning(
        "Start at 9, increase by 4, triple the result, then remove 6. What remains?"
    )
    roman = solve_structured_reasoning(
        "Sara ke paas 12 rupay thay, 8 aur milay, phir double kiye aur 5 kharch kiye. Kitne bache?"
    )
    assert english is not None and english["answer"] == "33"
    assert roman is not None and roman["answer"] == "35"


def test_transitive_deduction_generalizes_all_are_and_plural_categories():
    result = solve_structured_reasoning(
        "All sparrows are birds. Every bird is an animal. Mina is a sparrow. "
        "Which category is guaranteed for Mina?"
    )
    assert result is not None and result["answer"] == "animal"
