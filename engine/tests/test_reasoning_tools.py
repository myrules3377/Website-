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
