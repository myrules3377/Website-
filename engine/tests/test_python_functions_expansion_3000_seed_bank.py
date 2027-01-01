from collections import Counter
from own_model.python_functions_expansion_3000_seed_bank import CASES, MODES, build_examples

def test_generates_exactly_3000_unique_examples():
 rows=build_examples(); assert len(CASES)==150 and len(MODES)==20 and len(rows)==3000
 assert len({r["task_id"] for r in rows})==3000

def test_every_contract_has_twenty_modes():
 counts=Counter(r["dimension"] for r in build_examples())
 assert len(counts)==150 and set(counts.values())=={20}

def test_examples_are_new_vs_earlier_batches():
 from own_model.python_functions_expansion_2200_seed_bank import build_examples as build_2200
 from own_model.python_functions_expansion_1500_seed_bank import build_examples as build_1500
 new_ids={r["task_id"] for r in build_examples()}
 prior_ids=({r["task_id"] for r in build_2200()} |
            {r["task_id"] for r in build_1500()})
 assert len(new_ids)==3000
 assert not (new_ids & prior_ids)

def test_required_content_and_provenance():
 for r in build_examples():
  assert r["category"]=="python-functions" and r["prompt"] and r["solution"] and r["expected_answer"]
  assert r["source_type"]=="project-authored-synthetic" and r["license"]=="CC0-1.0"
  assert r["generator_version"]=="1.0.0-python-functions-3000"
