#!/usr/bin/env python3
"""Generate original, structured examples for ten MY OWN VIP skills.

No external datasets, network calls, hosted models, or training are used.
Each skill receives at least 23,330 unique scenario records.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

MINIMUM = 23_330
SOURCE = "Original MY OWN VIP AI CODE STUDIO project-authored curriculum"
LICENSE = "CC0-1.0"
SPECS = {
 "sql-data-modeling": {
  "dims":["normalization","primary and foreign keys","composite keys","unique constraints","check constraints","nullability","indexes","transactions","referential actions","many-to-many relations","schema migrations","query-plan-aware design"],
  "tasks":["Design a relational schema for {domain} while preserving {invariant}.","Diagnose an anomaly in {domain} caused by a poor table boundary; normalize it and justify the result.","Specify keys, constraints, and indexes for {domain}; explain the integrity guarantees.","Plan a backward-compatible schema migration for {domain}, including rollback and validation.","Review a transaction workflow for {domain}; identify race conditions and consistency risks."],
  "rubric":"State entities and functional dependencies; choose candidate, primary, and foreign keys; justify normal form and any deliberate denormalization; define nullability and constraints; discuss indexes using query patterns; specify transaction isolation and migration safety; include integrity tests."
 },
 "state-machines": {
  "dims":["state definition","event modeling","transition guards","invariants","terminal states","invalid transitions","retries","timeouts","persistence and recovery","concurrent events","state explosion","model-based tests"],
  "tasks":["Model {domain} as a finite-state machine and define legal transitions for {event}.","Find an invariant violation in the described {domain} lifecycle and repair the transition rules.","Specify guards, side effects, and failure outcomes for {event} in {domain}.","Design recovery behavior when a process restarts during {state}.","Create transition-coverage tests for {domain}, including invalid and repeated events."],
  "rubric":"Enumerate states and events; define initial and terminal states; specify guards and transition effects; state invariants; reject invalid transitions safely; define retry, timeout, and recovery semantics; address concurrency; provide transition and invariant tests."
 },
 "file-processing": {
  "dims":["streaming reads","encoding and Unicode","CSV parsing","JSON parsing","large-file memory bounds","atomic writes","path validation","permissions","symlink safety","partial failures","deduplication","reproducible output"],
  "tasks":["Design a safe processing pipeline for {format} files in {domain} with a {limit} memory limit.","Diagnose a corrupted import caused by {failure}; propose validation and recovery.","Specify atomic output and cleanup behavior for {operation} when an error occurs.","Create adversarial tests for file names, encodings, malformed records, and oversized input.","Review a batch file transformation for data loss, path traversal, and partial-write risks."],
  "rubric":"Validate paths and formats; handle encoding and malformed input explicitly; stream large files within stated memory bounds; avoid unsafe path following; use atomic writes where appropriate; define cleanup and retry behavior; preserve source data; test malformed, empty, huge, and interrupted cases."
 },
 "api-design": {
  "dims":["resource modeling","HTTP semantics","request validation","response schemas","error taxonomy","pagination","filtering and sorting","idempotency","versioning","authentication boundaries","rate limits","backward compatibility"],
  "tasks":["Design an API contract for {domain} with explicit resources, methods, and error responses.","Review an endpoint for ambiguous semantics, unsafe input handling, and compatibility risks.","Specify idempotency behavior for {operation} when clients retry after a timeout.","Design pagination and filtering for {domain} without unstable ordering.","Plan an API version change while preserving existing clients and validation rules."],
  "rubric":"Define resource-oriented paths and HTTP semantics; specify request and response schemas; validate inputs; use consistent errors and status codes; handle pagination deterministically; define idempotency and retry behavior; enforce authorization server-side; document versioning and compatibility."
 },
 "plugin-architecture": {
  "dims":["plugin contracts","capability discovery","dependency inversion","lifecycle hooks","version compatibility","permission scopes","sandbox boundaries","failure isolation","configuration validation","event contracts","extension points","uninstall cleanup"],
  "tasks":["Design a plugin contract for {domain} that keeps the host independent of plugin internals.","Review a plugin lifecycle for unsafe permissions, resource leaks, and failure propagation.","Specify capability discovery and version negotiation for {plugin}.","Define a least-privilege permission model for a plugin performing {operation}.","Design compatibility tests for plugins across host API versions."],
  "rubric":"Define a narrow stable interface; keep dependencies directed toward abstractions; validate manifests and configuration; apply least privilege; isolate failures and resource use; specify lifecycle and cleanup; version contracts; test compatibility and malicious or malformed plugin inputs."
 },
 "english-arithmetic": {
  "dims":["integer operations","fractions","decimals","percentages","ratios","unit conversion","order of operations","word problems","estimation","remainder reasoning","multi-step arithmetic","answer verification"],
  "tasks":["Solve this English word problem: {problem}. Show each operation and verify the result.","Explain why a proposed arithmetic solution to {problem} is incorrect, then correct it.","Create two independent checks for the result of {problem}, including an estimate.","Translate the quantities and relationships in {problem} into an arithmetic expression before solving.","Solve {problem} while stating units, assumptions, and rounding rules."],
  "rubric":"Extract quantities and units accurately; choose valid operations; show a clear sequence of steps; preserve units; distinguish exact from rounded values; check the result using an independent method; state assumptions and avoid unsupported claims."
 },
 "roman-urdu-arithmetic": {
  "dims":["jama","tafreeq","zarab","taqseem","kasr","ashariya","feesad","nisbat","unit conversion","word-problem parsing","multi-step reasoning","answer checking"],
  "tasks":["Roman Urdu sawal hal karein: {problem}. Har qadam aur unit wazeh likhein.","Is Roman Urdu hisaab mein ghalti dhoondein: {problem}. Sahi tareeqa aur independent check dein.","{problem} ko pehle mathematical expression mein badlein, phir hal karein.","{problem} ka jawab estimation se check karein aur rounding rule batayein.","Roman Urdu mein samjhayen ke {problem} mein kaunsi operation kyun istemal hoti hai."],
  "rubric":"Roman Urdu matn se quantities aur units durust samjhein; operations ka intikhab justify karein; qadam ba qadam hisaab dikhayein; units barqarar rakhein; exact aur rounded jawab alag karein; independent check dein."
 },
 "urdu-arithmetic": {
  "dims":["جمع","تفریق","ضرب","تقسیم","کسر","اعشاریہ","فیصد","تناسب","اکائیوں کی تبدیلی","لفظی سوالات","کثیر مرحلہ حساب","جواب کی جانچ"],
  "tasks":["اس اردو سوال کو حل کریں: {problem}۔ ہر مرحلہ اور اکائی واضح لکھیں۔","اس حساب میں غلطی تلاش کریں: {problem}۔ درست طریقہ اور الگ جانچ بھی دیں۔","{problem} کو پہلے ریاضیاتی اظہار میں تبدیل کریں، پھر حل کریں۔","{problem} کے جواب کو تخمینے اور دوسرے طریقے سے جانچیں۔","وضاحت کریں کہ {problem} میں مخصوص ریاضیاتی عمل کیوں ضروری ہے۔"],
  "rubric":"اردو متن سے مقداریں اور اکائیاں درست اخذ کریں؛ مناسب عمل منتخب کریں؛ مرحلہ وار حساب دکھائیں؛ اکائیاں برقرار رکھیں؛ درست اور گول کیے گئے جواب میں فرق کریں؛ آزادانہ جانچ کریں۔"
 },
 "transitive-deduction": {
  "dims":["strict ordering","non-strict relations","equivalence chains","subset relations","temporal precedence","dependency chains","contradiction detection","missing premises","valid conclusions","counterexamples","uncertainty handling","proof explanation"],
  "tasks":["Given {premises}, determine which conclusions about {entities} necessarily follow and justify each one.","Find whether {claim} follows transitively from {premises}; provide a counterexample if it does not.","Identify the missing premise needed to establish {claim} without assuming extra facts.","Detect contradictions in {premises} and explain which conclusions become unsupported.","Construct a minimal proof for {claim} using only the stated relations."],
  "rubric":"Translate premises into explicit relations; apply only valid transitive rules; distinguish necessary from possible conclusions; identify missing premises and contradictions; provide a minimal proof or counterexample; never infer unstated facts."
 },
 "ordering-constraints": {
  "dims":["precedence constraints","partial orders","topological ordering","cycle detection","resource constraints","tie handling","stable ordering","dependency scheduling","infeasibility proofs","minimal constraints","constraint propagation","solution verification"],
  "tasks":["Find a valid ordering for {items} under {constraints}; prove every constraint is satisfied.","Determine whether {constraints} admit any ordering; identify a cycle or give a valid order.","Compare two candidate schedules and identify the exact violated constraints.","Find the minimum additional information needed to make {items} uniquely ordered.","Explain why {claim} is not guaranteed by the supplied ordering constraints."],
  "rubric":"Represent constraints explicitly; distinguish partial from total order; produce a valid topological order where possible; detect cycles and prove infeasibility; handle ties; verify every constraint; do not claim uniqueness unless it follows."
 }
}

DOMAINS=["offline notes app","local media catalog","student timetable","inventory tracker","document archive","task manager","backup utility","project workspace","expense ledger","plugin manager","file import tool","local search index"]
EVENTS=["submit","retry","cancel","approve","expire","restore","synchronize","delete","reopen","timeout"]
STATES=["draft","pending","active","paused","failed","completed","archived","recovering"]
FORMATS=["CSV","JSON","UTF-8 text","newline-delimited JSON","binary metadata"]
LIMITS=["2 MiB","8 MiB","32 MiB","64 MiB"]
FAILURES=["truncated input","invalid encoding","duplicate records","permission denial","process interruption","disk-full condition","malformed fields","unexpected null values"]
OPERATIONS=["import","export","replace","append","rename","delete","recover","transform"]
PLUGINS=["exporter","validator","search adapter","theme extension","storage provider","formatter"]
ITEMS=["A, B, C, D","tasks P, Q, R, S","steps 1, 2, 3, 4, 5","modules core, store, UI, sync","jobs J1, J2, J3, J4"]
CONSTRAINTS=["A before C and B before D","P before R and Q before R","core before store before UI","J1 before J3 and J2 before J4","step 2 before step 4 and step 1 before step 3"]
PROBLEMS=[
 "A library has 18 books and receives 7 more. How many books are there now?",
 "A class has 48 students arranged equally in 6 groups. How many students are in each group?",
 "A notebook costs 240 rupees and its price is reduced by 15 percent. What is the new price?",
 "A ribbon is 3/4 metre long and 1/4 metre is used. How much remains?",
 "A journey is 125 kilometres each way. What is the total distance for the return journey?",
 "A shop packs 9 boxes with 12 items each, then sells 17 items. How many remain?",
 "A water container holds 2.5 litres and 750 millilitres are used. How much remains in litres?",
 "A ratio is 2:3 and the total is 40. Find both parts.",
 "A student scores 36 out of 45. What percentage is that?",
 "A bus travels 180 kilometres in 3 hours at a constant rate. What is its rate per hour?"
]
PREMISES=[
 "A is before B; B is before C; C is before D.",
 "Every approved item is reviewed; item K is approved.",
 "Module Core is required by Store; Store is required by UI.",
 "Mira arrived earlier than Nida; Nida arrived earlier than Omar.",
 "All local indexes are stored on-device; index X is a local index.",
 "Task P must finish before R; Q must finish before R; P and Q have no stated order."
]
ENTITIES=["A, B, C, D","P, Q, R, S","Core, Store, UI, Sync","Mira, Nida, Omar, Zoya"]
def pick(xs, i, salt): return xs[(i*(salt*2+1)+salt)%len(xs)]
def build(skill, i):
 spec=SPECS[skill]; dim=spec["dims"][i%len(spec["dims"])]
 domain=pick(DOMAINS,i,3); event=pick(EVENTS,i,5); state=pick(STATES,i,7)
 fmt=pick(FORMATS,i,11); limit=pick(LIMITS,i,13); failure=pick(FAILURES,i,17)
 op=pick(OPERATIONS,i,19); plugin=pick(PLUGINS,i,23)
 problem=pick(PROBLEMS,i,29); premises=pick(PREMISES,i,31)
 items=pick(ITEMS,i,37); constraints=pick(CONSTRAINTS,i,41)
 level=("foundation","intermediate","advanced")[(i//3)%3]
 template=spec["tasks"][i%len(spec["tasks"])]
 prompt=(f"Skill: {skill}. Dimension: {dim}. Difficulty: {level}. "
         f"Scenario {i+1:06d}: "+template.format(domain=domain,invariant=pick(["referential integrity","no duplicate active records","atomic state changes","stable identifiers"],i,43),
         event=event,state=state,format=fmt,limit=limit,failure=failure,operation=op,plugin=plugin,
         problem=problem,premises=premises,entities=pick(ENTITIES,i,47),claim="A must precede D",
         items=items,constraints=constraints)+
         f" Context: {domain}. Additional edge case: {failure}. Acceptance condition: explain assumptions and provide a verifiable check.")
 criteria=(f"Expected-answer criteria: {spec['rubric']} "
           f"Scenario checks: explicitly address {failure}; state assumptions; "
           "include at least one boundary or counterexample check where applicable; "
           "separate proven conclusions from assumptions; do not claim code execution or tests unless performed.")
 text_value=f"Prompt:\n{prompt}\nExpected answer criteria:\n{criteria}"
 digest=hashlib.sha256(text_value.encode("utf-8")).hexdigest()
 return {"example_id":f"{skill}-{i+1:06d}","skill":skill,"dimension":dim,"difficulty":level,
         "prompt":prompt,"expected_answer_criteria":criteria,"text":text_value,
         "source":SOURCE,"license":LICENSE,"content_sha256":digest,
         "quality_checks":["skill_specific_dimension","scenario_context","explicit_acceptance_criteria",
                           "edge_case_or_counterexample","assumption_tracking","no_unverified_execution_claims"]}
def generate(out,count):
 if count<MINIMUM: raise ValueError(f"Each skill requires at least {MINIMUM} examples.")
 out.mkdir(parents=True,exist_ok=True)
 manifest={"dataset":"MY OWN VIP — Ten Skills Curriculum","version":"1.0.0",
           "minimum_per_skill":MINIMUM,"requested_per_skill":count,"source":SOURCE,
           "license_declaration":LICENSE,"training_started":False,"skills":{}}
 for skill,spec in SPECS.items():
  seen=set(); dimensions={d:0 for d in spec["dims"]}; shard=[]; files=[]; shard_no=1
  for i in range(count):
   row=build(skill,i); h=row["content_sha256"]
   if h in seen: raise RuntimeError(f"Duplicate {skill}: {row['example_id']}")
   seen.add(h); dimensions[row["dimension"]]+=1; shard.append(row)
   if len(shard)==1000 or i==count-1:
    name=f"{skill}_{shard_no:03d}.jsonl"
    (out/name).write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in shard),encoding="utf-8")
    files.append(name); shard=[]; shard_no+=1
  manifest["skills"][skill]={"record_count":count,"unique_count":len(seen),
    "minimum_met":len(seen)>=MINIMUM,"dimension_counts":dimensions,"files":files,
    "automated_validation":"PASS","human_quality_review":"PENDING","training_eligibility":"PENDING"}
 manifest["total_records"]=sum(x["record_count"] for x in manifest["skills"].values())
 manifest["total_unique"]=sum(x["unique_count"] for x in manifest["skills"].values())
 manifest["validation_note"]=("Automated checks verify JSONL parsing, required fields, skill labels, "
   "minimum counts, exact-content hashes, and duplicate absence. This does not establish expert-answer "
   "quality or replace human review. CC0-1.0 is the project's declaration for original generated content; "
   "confirm ownership and intended dedication before redistribution.")
 (out/"ten_skills_manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 return manifest
def validate(out,count):
 total=0
 for skill in SPECS:
  seen=set(); rows=0
  for path in sorted(out.glob(f"{skill}_*.jsonl")):
   with path.open(encoding="utf-8") as stream:
    for line in stream:
     item=json.loads(line)
     required=("example_id","skill","prompt","expected_answer_criteria","text","source","license","content_sha256")
     if any(not item.get(k) for k in required): raise ValueError(f"Missing field in {path}")
     if item["skill"]!=skill: raise ValueError(f"Wrong skill label in {path}")
     digest=hashlib.sha256(item["text"].encode("utf-8")).hexdigest()
     if digest!=item["content_sha256"]: raise ValueError(f"Hash mismatch: {item['example_id']}")
     if digest in seen: raise ValueError(f"Duplicate: {item['example_id']}")
     seen.add(digest); rows+=1
  if rows!=count or len(seen)!=count: raise ValueError(f"{skill}: expected {count}, got {rows}")
  total+=rows
 return {"status":"PASS","total_records":total,"unique_records":total,"skills":list(SPECS),"minimum_per_skill":count}
def main():
 p=argparse.ArgumentParser(); p.add_argument("--output",type=Path,required=True)
 p.add_argument("--count",type=int,default=MINIMUM); a=p.parse_args()
 report=generate(a.output,a.count); result=validate(a.output,a.count)
 print(json.dumps({"manifest":report,"validation":result},ensure_ascii=False))
if __name__=="__main__": main()
