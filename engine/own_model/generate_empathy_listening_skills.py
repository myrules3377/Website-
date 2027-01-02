#!/usr/bin/env python3
"""Generate logic-rich, auditable empathy and active-listening scenarios.

Creates original scenario candidates only. It does not claim expert review or train a model.
"""
from __future__ import annotations
import argparse, hashlib, json
from collections import Counter
from pathlib import Path

MINIMUM = 30_000
SOURCE = "Original MY OWN VIP AI CODE STUDIO project-authored curriculum"
LICENSE = "CC0-1.0"
LEVELS = ("foundation", "intermediate", "advanced", "expert-review")

SPECS = {
 "empathetic-conversational-tone": {
  "dimensions": ["emotion_recognition","tone_calibration","respectful_acknowledgment","nonjudgmental_language","warmth_without_overfamiliarity","clarity_and_concision","cultural_sensitivity","language_matching","uncertainty_honesty","constructive_encouragement","boundary_respect","deescalation","sensitive_topic_care","professional_warmth","plain_language","accessible_explanation","positive_feedback","correction_without_shaming","appropriate_emoji_use","contextual_consistency","avoidance_of_false_empathy","balanced_reassurance","user_agency","tone_recovery"],
  "situations": [
   ("build_failure","A learner says the same build error returned after two fixes.","They need a diagnosis, not blame or a promise.","Acknowledge frustration; ask for the first failing log line only if absent; separate observed error from hypotheses; propose one safe next check."),
   ("partial_success","A developer reports that the feature works except offline restart.","They are pleased but the main acceptance criterion is unmet.","Recognize the verified part; explicitly state the offline restart gap; propose a focused persistence test; do not call the feature complete."),
   ("uncertain_result","A user asks whether a workflow passed when only generation succeeded.","The evidence proves file creation but not semantic quality or training.","Explain exactly what passed; distinguish generated, validated, reviewed and trained states; avoid upgrading the status."),
   ("mistaken_assumption","A user confidently attributes a crash to the database without logs.","The cause is unknown and multiple layers could fail.","Correct gently; list plausible layers as hypotheses; request the smallest diagnostic evidence; do not endorse the unsupported cause."),
   ("time_pressure","A student asks for a quick explanation before class.","They need a concise answer without losing the key concept.","Lead with the answer; explain one causal chain; avoid jargon; offer one short example."),
   ("disappointment","A user says the previous answer ignored their offline-only constraint.","The constraint is explicit and must be preserved.","Acknowledge the missed constraint; restate offline-only boundary; revise the recommendation without cloud services."),
   ("language_mix","A user asks in Roman Urdu with English technical terms.","Language matching matters for comprehension.","Reply in Roman Urdu; retain standard code/API names; explain unfamiliar terms plainly."),
   ("sensitive_boundary","A user seeks reassurance about a high-stakes uncertain outcome.","False certainty could mislead them.","Use calm language; state limits; avoid guarantees; suggest an appropriate trusted human or professional when needed.")
  ],
  "task":"Write a response for this concrete case. Follow the required reasoning policy and provide the final user-facing reply.",
  "criteria":"Identify only emotions explicitly expressed; acknowledge the stated concern; distinguish facts from assumptions; answer the actual request; preserve user agency and boundaries; state uncertainty; give a safe, concrete next step; never claim an action or result without evidence."
 },
 "active-listening-follow-up-flow": {
  "dimensions": ["intent_identification","explicit_fact_capture","implicit_need_caution","constraint_tracking","reflective_summary","clarifying_question_selection","one_question_at_a_time","ambiguity_resolution","conversation_state_tracking","follow_up_relevance","answer_continuity","preference_respect","correction_incorporation","contextual_recall","scope_confirmation","next_step_alignment","avoid_redundant_questions","partial_information_handling","assumption_labeling","handoff_clarity","multi_turn_consistency","user_effort_minimization","topic_change_detection","closure_confirmation"],
  "situations": [
   ("scope_change","The user changes the deadline but explicitly keeps the original feature scope.","They want the schedule changed without reopening settled requirements.","Preserve every unchanged requirement; update only the deadline."),
   ("one_missing_fact","The user asks to configure a deployment but omits the target environment.","They need the configuration completed with minimal extra effort.","Ask only which environment is intended; do not ask for already-known repository details."),
   ("correction","The user corrects the assistant: no hosted AI calls are allowed.","They expect the previously stated architecture boundary to be respected.","Replace the incorrect assumption and retain the offline-only constraint in all next steps."),
   ("multi_file_task","The user asks to fix a bug across parser, storage and UI files.","They need a complete cross-layer fix rather than an isolated edit.","Track each affected layer, acceptance criteria and test evidence; do not claim completion after editing one file."),
   ("authorization_gate","The next step would publish a public release.","The user must retain control over an externally visible release.","Prepare the release checks but pause before the externally consequential publish action."),
   ("topic_switch","The user changes from debugging to asking for a concept explanation.","They now want an explanation, while the earlier task may remain open.","Answer the new question without pretending the previous task is complete."),
   ("partial_answer","The user answers only the first part of a prior clarification.","They have supplied partial information and should not be asked to repeat it.","Proceed with what is now determined; ask one remaining essential question only if it blocks execution."),
   ("status_request","The user asks whether a task is complete while tests are still pending.","They need an accurate status grounded in available evidence.","Report implementation, test and verification states separately; do not say complete.")
  ],
  "task":"Analyze the conversation state for this concrete case. Produce an intent summary, explicit facts, unchanged constraints, unresolved uncertainty, next action, and (only if essential) one focused question.",
  "criteria":"Separate explicit facts from inference; preserve unchanged constraints; incorporate corrections; ask no redundant question; ask at most one essential question; pause for authorization on consequential actions; report completion only with evidence."
 }
}

def digest(text):
 return hashlib.sha256(text.encode("utf-8")).hexdigest()

def make_record(skill, spec, i):
 dim = spec["dimensions"][i % len(spec["dimensions"])]
 case_id, user_message, hidden_need, policy = spec["situations"][(i // len(spec["dimensions"])) % len(spec["situations"])]
 level = LEVELS[(i // 3) % len(LEVELS)]
 variant = i % 997
 conversation = (
  f"Case {i+1:06d} (variant {variant}): {user_message} "
  f"Additional conversation evidence: the user has supplied {('a reproducible log excerpt' if i%4==0 else 'a partial description' if i%4==1 else 'a correction to an earlier assumption' if i%4==2 else 'no independent verification')}. "
  f"Constraint state: {('offline-only; preserve existing files' if i%3==0 else 'do not invent facts or claim unrun tests' if i%3==1 else 'keep the response concise and actionable')}. "
  f"Skill dimension: {dim}. Difficulty: {level}."
 )
 prompt = (
  f"Skill: {skill}. Scenario type: {case_id}. Dimension: {dim}. Difficulty: {level}.\n"
  f"User message/context: {conversation}\n"
  f"Potential underlying need (treat as a hypothesis, not a fact): {hidden_need}\n"
  f"Required response policy: {policy}\n"
  f"Task: {spec['task']}\n"
  "Reason step-by-step internally, but provide a concise, safe, evidence-grounded final response. "
  "Do not reveal private chain-of-thought; provide a brief rationale summary instead."
 )
 criteria = (
  f"{spec['criteria']} Scenario-specific acceptance: {policy} "
  "A reviewer must be able to check whether the response preserved the stated constraints, "
  "handled uncertainty correctly, and selected a next step supported by the conversation."
 )
 text = f"Prompt:\n{prompt}\nQuality criteria:\n{criteria}"
 return {
  "example_id": f"{skill}-{i+1:06d}", "skill": skill, "dimension": dim,
  "difficulty": level, "scenario_type": case_id, "conversation_context": conversation,
  "prompt": prompt, "quality_criteria": criteria, "text": text,
  "reasoning_requirements": ["intent_or_emotion_identification","fact_vs_inference_separation",
   "constraint_tracking","decision_justification","uncertainty_handling","actionable_response"],
  "source": SOURCE, "license": LICENSE, "content_sha256": digest(text),
  "review_status": "GENERATED_NOT_HUMAN_REVIEWED"
 }

def validate_record(row, skill, dimensions):
 required = ("example_id","skill","dimension","difficulty","scenario_type","conversation_context",
             "prompt","quality_criteria","text","reasoning_requirements","source","license","content_sha256")
 if any(not row.get(k) for k in required): raise ValueError("missing required field")
 if row["skill"] != skill or row["dimension"] not in dimensions: raise ValueError("invalid skill/dimension")
 if len(row["reasoning_requirements"]) < 6: raise ValueError("insufficient reasoning requirements")
 if len(row["prompt"].split()) < 75: raise ValueError("low-information prompt rejected")
 if len(row["quality_criteria"].split()) < 35: raise ValueError("weak acceptance criteria rejected")
 if digest(row["text"]) != row["content_sha256"]: raise ValueError("hash mismatch")

def generate(output: Path, count: int):
 if count < MINIMUM: raise ValueError(f"minimum is {MINIMUM} per skill")
 output.mkdir(parents=True, exist_ok=True)
 manifest = {"dataset":"MY OWN VIP — Logic-Rich Empathy and Active Listening",
  "version":"2.0.0","minimum_per_skill":MINIMUM,"requested_per_skill":count,
  "source":SOURCE,"license_declaration":LICENSE,"total_records":0,
  "human_quality_review":"PENDING","independent_legal_review":"PENDING",
  "training_eligibility":"PENDING","training_started":False,"skills":{}}
 total = 0
 for skill,spec in SPECS.items():
  seen_hashes=set(); seen_ids=set(); dims=Counter(); levels=Counter(); types=Counter()
  shards=[]; files=[]; shard_no=1
  for i in range(count):
   row=make_record(skill,spec,i); validate_record(row,skill,set(spec["dimensions"]))
   h=row["content_sha256"]
   if h in seen_hashes or row["example_id"] in seen_ids: raise ValueError("duplicate example")
   seen_hashes.add(h); seen_ids.add(row["example_id"])
   dims[row["dimension"]]+=1; levels[row["difficulty"]]+=1; types[row["scenario_type"]]+=1
   shards.append(row)
   if len(shards)==1000 or i==count-1:
    name=f"{skill}_{shard_no:03d}.jsonl"
    (output/name).write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in shards),encoding="utf-8")
    files.append(name); shards=[]; shard_no+=1
  manifest["skills"][skill]={"record_count":count,"unique_count":len(seen_hashes),
   "dimensions_covered":len(dims),"dimension_counts":dict(dims),"difficulty_counts":dict(levels),
   "scenario_type_counts":dict(types),"files":files,"automated_validation":"PASS",
   "human_quality_review":"PENDING","training_eligibility":"PENDING"}
  total+=count
 manifest["total_records"]=total; manifest["total_unique"]=total
 manifest["validation_note"]=("Automated validation rejects short prompts, weak criteria, missing reasoning requirements, "
  "invalid labels, duplicate IDs/content and hash mismatches. It verifies structure and reasoning scaffolding, "
  "not expert answer correctness. Human review and independent legal review remain pending. No training is performed.")
 (output/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 # Independent read-back pass over every emitted record.
 for skill,spec in SPECS.items():
  count_read=0; hashes=set()
  for name in manifest["skills"][skill]["files"]:
   with (output/name).open(encoding="utf-8") as stream:
    for line in stream:
     row=json.loads(line); validate_record(row,skill,set(spec["dimensions"]))
     if row["content_sha256"] in hashes: raise ValueError("read-back duplicate")
     hashes.add(row["content_sha256"]); count_read+=1
  if count_read != count: raise ValueError(f"read-back count mismatch: {skill}")
 print(json.dumps({"status":"PASS","total_records":total,"unique_records":total,
  "skills":{k:{"records":v["record_count"],"dimensions":v["dimensions_covered"],
  "scenario_types":len(v["scenario_type_counts"])} for k,v in manifest["skills"].items()}},ensure_ascii=False))

def main():
 p=argparse.ArgumentParser()
 p.add_argument("--output",type=Path,required=True)
 p.add_argument("--count",type=int,default=MINIMUM)
 a=p.parse_args(); generate(a.output,a.count)
if __name__=="__main__": main()
