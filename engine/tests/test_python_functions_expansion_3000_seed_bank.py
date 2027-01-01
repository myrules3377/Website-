from collections import Counter
from own_model.python_functions_expansion_3000_seed_bank import CASES, MODES, build_examples

def test_generates_exactly_3000_unique_examples():
 rows=build_examples(); assert len(CASES)==150 and len(MODES)==20 and len(rows)==3000
 assert len({r["task_id"] for r in rows})==3000

def test_every_contract_has_twenty_modes():
 counts=Counter(r["dimension"] for r in build_examples())
 assert len(counts)==150 and set(counts.values())=={20}

def test_contracts_are_new_vs_earlier_batches():
 from own_model.python_functions_expansion_2200_seed_bank import CASES as b2200
 from own_model.python_functions_expansion_1500_seed_bank import CASES as b1500
 assert not ({r[0] for r in CASES}&{r[0] for r in b2200})
 assert not ({r[0] for r in CASES}&{r[0] for r in b1500})

def test_required_content_and_provenance():
 for r in build_examples():
  assert r["category"]=="python-functions" and r["prompt"] and r["solution"] and r["expected_answer"]
  assert r["source_type"]=="project-authored-synthetic" and r["license"]=="CC0-1.0"
  assert r["generator_version"]=="1.0.0-python-functions-3000"
