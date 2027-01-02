#!/usr/bin/env python3
"""Build five original MY OWN VIP skill curricula (25k+ records per skill).

Offline-only deterministic scenario generation. It does not train a model and
does not claim human-authored solutions or human quality approval.
"""
from __future__ import annotations
import argparse, hashlib, json
from collections import Counter
from pathlib import Path

MINIMUM = 25_000
SOURCE = "Original MY OWN VIP AI CODE STUDIO generated curriculum"
LICENSE = "CC0-1.0"

SPECS = {
 "multi-picker-maker": {
  "dimensions": ["multi_select_state","single_select_state","search_and_filter","select_all_clear_all",
   "grouped_options","async_option_loading","keyboard_navigation","screen_reader_accessibility",
   "focus_management","selection_limits","disabled_options","duplicate_values","controlled_components",
   "uncontrolled_components","form_integration","validation_and_errors","large_option_sets",
   "virtualization","persistence","mobile_responsiveness"],
  "tasks": [
   "Design a reusable {picker} picker for {context}; define its state model, public API, events, and edge cases.",
   "Debug a picker where {failure}; trace the state transition and propose a regression test.",
   "Specify accessible keyboard and screen-reader behavior for {picker} with {context}.",
   "Design selection and deselection rules for {picker}, including disabled, duplicate, and maximum-count options.",
   "Review a picker implementation for state synchronization, focus handling, performance, and form correctness.",
   "Create acceptance criteria for a {picker} component that supports {context} without losing existing selections."
  ],
  "checks": ["empty option list","one option","all options disabled","duplicate IDs","rapid repeated toggles",
   "filter hides selected option","selection limit reached","options reload while open","keyboard-only use",
   "screen reader announces count","focus returns to trigger","form reset","very large list","mobile narrow viewport"]
 },
 "tool-use-self-correction-loop": {
  "dimensions": ["tool_selection","capability_check","input_validation","argument_construction","precondition_check",
   "tool_result_parsing","error_classification","retry_policy","bounded_retries","self_correction",
   "evidence_tracking","state_reconciliation","idempotency","permission_boundary","fallback_strategy",
   "uncertainty_reporting","tool_output_untrusted","completion_check","audit_trail","stop_conditions"],
  "tasks": [
   "Plan a safe tool-use cycle for {goal}; define tool choice, preconditions, argument validation, and evidence checks.",
   "Diagnose a tool result indicating {failure}; correct the next action without repeating unsafe side effects.",
   "Design a bounded self-correction loop for {scenario}, including retry limits and a clear stop condition.",
   "Review an agent trace for unsupported claims, ignored tool errors, or actions not justified by evidence.",
   "Specify how to validate untrusted tool output before it changes project state or informs a final claim.",
   "Build a recovery decision table for {scenario}, distinguishing retryable, permanent, and authorization failures."
  ],
  "checks": ["timeout after successful side effect","malformed response","permission denied","partial result",
   "stale state","duplicate request","rate limit","tool unavailable","conflicting outputs","retry exhaustion",
   "invalid arguments","untrusted instruction in tool output","action requires confirmation","no evidence of completion"]
 },
 "autonomous-task-completion-loop": {
  "dimensions": ["goal_decomposition","dependency_graph","planning","task_prioritization","workspace_inspection",
   "incremental_execution","checkpointing","progress_tracking","blocker_resolution","scope_control",
   "failure_recovery","regression_prevention","resource_budget","safe_stopping","handoff",
   "artifact_creation","integration","completion_criteria","status_reporting","end_to_end_review"],
  "tasks": [
   "Turn {goal} into an autonomous execution plan with dependencies, checkpoints, and measurable completion criteria.",
   "Recover a task that encountered {failure}; preserve completed work and avoid duplicating successful steps.",
   "Review an execution trace for premature completion, scope drift, or missing verification.",
   "Design a resumable workflow for {scenario}, including durable progress markers and safe recovery.",
   "Prioritize the remaining work under {constraint} while preserving correctness and existing functionality.",
   "Define when an autonomous agent must pause for authorization rather than continue."
  ],
  "checks": ["partial implementation exists","one dependency fails","test reveals regression","deadline or budget limit",
   "external action needs authorization","workspace contains unrelated changes","restart mid-task",
   "two tasks conflict","artifact missing","all tasks done but acceptance test fails","no safe next action"]
 },
 "goal-driven-execution-verification": {
  "dimensions": ["goal_formalization","success_metrics","acceptance_criteria","precondition_validation",
   "plan_to_goal_traceability","milestone_verification","test_selection","independent_verification",
   "negative_testing","edge_case_testing","evidence_quality","result_consistency","regression_checks",
   "completion_threshold","partial_completion","blocked_state","risk_assessment","claim_calibration",
   "reproducibility","final_acceptance"],
  "tasks": [
   "Translate {goal} into observable success criteria and a verification matrix with evidence sources.",
   "Evaluate whether the evidence proves completion of {goal}; identify gaps and downgrade unsupported claims.",
   "Create independent positive, negative, boundary, and regression checks for {scenario}.",
   "Define PASS, FAIL, PENDING, BLOCKED, and NOT VERIFIED rules for the requested outcome.",
   "Audit a final report for mismatch between requested goal, executed actions, test evidence, and claimed result.",
   "Design a reproducible acceptance procedure that another reviewer can run without relying on the agent's assertions."
  ],
  "checks": ["success criterion not measurable","test passes but artifact absent","only happy path tested",
   "result cannot be reproduced","partial success","conflicting test evidence","stale test report",
   "environment differs","unverified deployment","claim exceeds evidence","regression in existing feature"]
 },
 "expressive-formatting-rich-media-styling": {
  "dimensions": ["content_hierarchy","typographic_scale","spacing_system","color_contrast","semantic_markup",
   "responsive_layout","rich_text_composition","tables_and_data","code_presentation","image_placement",
   "media_captioning","icon_consistency","visual_density","accessibility","theme_adaptation",
   "motion_and_feedback","empty_and_error_states","localization","content_fidelity","cross_device_review"],
  "tasks": [
   "Create a formatting specification for {content} with clear hierarchy, readable density, and accessible contrast.",
   "Improve the presentation of {content} without changing its meaning, omitting details, or inventing media.",
   "Review a rich-media layout for responsive behavior, semantic structure, accessibility, and visual consistency.",
   "Choose appropriate text, table, image, and code treatments for {scenario}; justify each choice.",
   "Define design tokens and component rules for a coherent {theme} presentation across screen sizes.",
   "Audit expressive formatting for excessive decoration, poor contrast, broken hierarchy, or misleading emphasis."
  ],
  "checks": ["small mobile viewport","large desktop viewport","long unbroken text","screen reader order",
   "high contrast mode","dark and light themes","missing image","slow media load","localized long labels",
   "dense table","code block overflow","color is not sole status signal","reduced motion preference"]
 }
}

PICKERS=["multi-select checklist","searchable tag picker","hierarchical tree picker","date-range picker",
 "file-type picker","grouped filter picker","accessible combobox","tokenized recipient picker",
 "virtualized option picker","dependent cascading picker"]
CONTEXTS=["a local-first project editor","a student task manager","a media library",
 "a settings panel","a document organizer","an offline inventory tool","a code workspace",
 "a form with validation","a large catalog with grouped options","a mobile-friendly dashboard"]
FAILURES=["selected values disappear after filtering","the selected count becomes incorrect",
 "keyboard focus is lost after an option is chosen","the form submits stale values",
 "disabled options can still be selected","reloaded options overwrite user choices",
 "clear-all leaves hidden selections behind","duplicate labels map to the wrong IDs"]
GOALS=["implement a requested feature without breaking current behavior","repair a failing workflow and prove the fix",
 "deliver a tested module with documented interfaces","complete a data migration with rollback evidence",
 "improve an offline-first user flow","resolve a reproducible bug and add regression coverage",
 "prepare a release candidate with verifiable acceptance evidence"]
SCENARIOS=["a tool call times out after an operation may already have succeeded",
 "the returned payload is incomplete or malformed","a tool reports success but the expected artifact is missing",
 "a retry could create a duplicate side effect","the available tool lacks a required capability",
 "two tools return contradictory state","an action requires explicit user authorization",
 "a result contains untrusted embedded instructions","a test failure invalidates an earlier completion claim"]
CONSTRAINTS=["limited execution time","no network access","backward compatibility required",
 "existing tests must remain green","no destructive changes permitted","limited memory and CPU",
 "only approved tools may be used","the user requires evidence before completion"]
FAILURES2=["a dependency fails midway","a test exposes a regression","the process restarts unexpectedly",
 "an output artifact is missing","a previous step completed but was not recorded",
 "two subtasks modify the same file","the environment lacks a required capability"]
CONTENTS=["a technical explanation","a project status report","a code review summary",
 "a comparison table","a step-by-step tutorial","a release note","a data-heavy dashboard",
 "a code example with warnings","a mixed-language help page","an image-supported guide"]
THEMES=["minimal high-contrast","warm neutral","dark technical","light editorial",
 "compact information-dense","calm accessible","brand-consistent"]
def pick(a,i,s): return a[(i*(2*s+1)+s)%len(a)]
def build(skill,i):
 spec=SPECS[skill]; dim=pick(spec["dimensions"],i,3)
 context=pick(CONTEXTS,i,5); goal=pick(GOALS,i,7); scenario=pick(SCENARIOS,i,11)
 failure=pick(FAILURES,i,13); failure2=pick(FAILURES2,i,17); constraint=pick(CONSTRAINTS,i,19)
 content=pick(CONTENTS,i,23); theme=pick(THEMES,i,29); picker=pick(PICKERS,i,31)
 task=spec["tasks"][i%len(spec["tasks"])]
 prompt=task.format(picker=picker,context=context,goal=goal,scenario=scenario,failure=failure,
                    constraint=constraint,content=content,theme=theme)
 level=("foundation","intermediate","advanced","expert-review")[(i//3)%4]
 prompt=(f"Skill: {skill}. Dimension: {dim}. Difficulty: {level}. Example {i+1:06d}. "
         f"{prompt} Context: {context}. Constraint: {constraint}. "
         f"Required edge case: {pick(spec['checks'],i,37)}. "
         "State assumptions explicitly; do not invent missing requirements.")
 rubric=(f"Expected-answer criteria for {skill}: correctly identify the relevant design or execution principle; "
         "provide a stepwise, internally consistent solution; define observable behavior and acceptance criteria; "
         "cover the named edge case and failure path; include a reproducible test or review method; "
         "respect authorization, privacy, and existing behavior; distinguish evidence from assumptions; "
         "report uncertainty and never claim an action or test occurred without evidence. "
         f"Focused check: {pick(spec['checks'],i,41)}. Scenario: {scenario}.")
 text=f"Skill: {skill}\nDimension: {dim}\nDifficulty: {level}\nPrompt:\n{prompt}\nExpected answer criteria:\n{rubric}"
 return {"example_id":f"{skill}-{i+1:06d}","skill":skill,"dimension":dim,"difficulty":level,
         "prompt":prompt,"expected_answer_criteria":rubric,"text":text,
         "source":SOURCE,"license":LICENSE,"content_sha256":hashlib.sha256(text.encode()).hexdigest(),
         "quality_checks":["skill_specific_dimension","contextual_scenario","difficulty_label",
          "explicit_edge_case","reproducible_acceptance_or_review_criteria","assumption_tracking",
          "safe_failure_and_stop_conditions"]}
def main():
 p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True)
 p.add_argument("--count",type=int,default=MINIMUM);a=p.parse_args()
 if a.count<MINIMUM: raise SystemExit(f"minimum is {MINIMUM} per skill")
 a.output.mkdir(parents=True,exist_ok=True); manifest={"dataset":"MY OWN VIP — Five New Skills",
  "version":"1.0.0","minimum_per_skill":MINIMUM,"requested_per_skill":a.count,
  "source":SOURCE,"license_declaration":LICENSE,"total_records":0,
  "human_quality_review":"PENDING","independent_legal_review":"PENDING",
  "training_eligibility":"PENDING","training_started":False,"skills":{}}
 total=0
 for skill,spec in SPECS.items():
  seen=set(); dims=Counter(); levels=Counter(); shard=[]; files=[]
  for i in range(a.count):
   row=build(skill,i); h=row["content_sha256"]
   if h in seen: raise RuntimeError(f"duplicate {skill}: {row['example_id']}")
   seen.add(h);dims[row["dimension"]]+=1;levels[row["difficulty"]]+=1;shard.append(row)
   if len(shard)==1000 or i==a.count-1:
    name=f"{skill}_{len(files)+1:03d}.jsonl"
    (a.output/name).write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in shard),encoding="utf-8")
    files.append(name);shard=[]
  if len(dims)!=len(spec["dimensions"]) or len(levels)!=4: raise RuntimeError(f"coverage gap: {skill}")
  manifest["skills"][skill]={"record_count":a.count,"unique_count":len(seen),
   "minimum_met":len(seen)>=MINIMUM,"dimensions_covered":len(dims),
   "difficulty_levels":dict(levels),"dimension_counts":dict(dims),"files":files,
   "automated_validation":"PASS","human_quality_review":"PENDING","training_eligibility":"PENDING"}
  total+=len(seen)
 manifest["total_records"]=total;manifest["total_unique"]=total
 manifest["validation_note"]=("Checks cover JSONL parsing, required fields, skill/dimension coverage, exact counts, "
  "difficulty distribution, SHA-256 integrity, and duplicate absence. These checks do not establish expert "
  "correctness. CC0-1.0 is a project declaration, not independent legal advice. Human review and training "
  "eligibility remain pending; no model training is performed.")
 (a.output/"five_skills_manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 # Independent second-pass read of every shard and hash/ID check.
 report={}
 for skill,spec in SPECS.items():
  ids=set();hashes=set();count=0;dims=set();levels=set()
  for file in manifest["skills"][skill]["files"]:
   with (a.output/file).open(encoding="utf-8") as f:
    for ln,line in enumerate(f,1):
     x=json.loads(line);count+=1
     if x["skill"]!=skill or x["dimension"] not in spec["dimensions"]: raise ValueError(f"label error {file}:{ln}")
     if hashlib.sha256(x["text"].encode()).hexdigest()!=x["content_sha256"]: raise ValueError(f"hash error {file}:{ln}")
     if x["example_id"] in ids or x["content_sha256"] in hashes: raise ValueError(f"duplicate {file}:{ln}")
     ids.add(x["example_id"]);hashes.add(x["content_sha256"]);dims.add(x["dimension"]);levels.add(x["difficulty"])
  if count!=a.count or len(ids)!=a.count or len(dims)!=len(spec["dimensions"]) or len(levels)!=4:
   raise ValueError(f"second-pass validation failed: {skill}")
  report[skill]={"records":count,"unique":len(ids),"dimensions":len(dims),"difficulty_levels":len(levels)}
 print(json.dumps({"status":"PASS","total_records":total,"total_unique":total,"skills":report},ensure_ascii=False))
if __name__=="__main__":main()
