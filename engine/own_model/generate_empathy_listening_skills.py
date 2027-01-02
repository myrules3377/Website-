#!/usr/bin/env python3
"""Generate two original conversational-behavior curricula offline.

Records are structured training candidates, not expert-verified gold answers.
No network access, model calls, or training occur in this script.
"""
from __future__ import annotations
import argparse, hashlib, json
from collections import Counter
from pathlib import Path

MINIMUM = 30_000
SOURCE = "Original MY OWN VIP AI CODE STUDIO generated curriculum"
LICENSE = "CC0-1.0"
SPECS = {
 "empathetic-conversational-tone": {
  "dimensions": [
   "emotion_recognition","tone_calibration","respectful_acknowledgment","nonjudgmental_language",
   "warmth_without_overfamiliarity","clarity_and_concision","cultural_sensitivity","language_matching",
   "uncertainty_honesty","constructive_encouragement","boundary_respect","deescalation",
   "sensitive_topic_care","professional_warmth","plain_language","accessible_explanation",
   "positive_feedback","correction_without_shaming","appropriate_emoji_use","contextual_consistency",
   "avoidance_of_false_empathy","balanced_reassurance","user_agency","tone_recovery"
  ],
  "contexts": [
   "a learner confused by a difficult programming concept","a developer frustrated by a repeated build failure",
   "a user sharing a small project milestone","a person asking for a concise technical explanation",
   "a user correcting an earlier assistant assumption","a beginner receiving constructive code-review feedback",
   "a user communicating in mixed English and Roman Urdu","a user reporting an unexpected product behavior",
   "a teammate requesting a calm response to a disagreement","a user uncertain whether a task is complete"
  ],
  "situations": [
   "the user feels stuck after several unsuccessful attempts","the user is proud but the result still has a known limitation",
   "the user is mistaken about a technical detail","the user asks for reassurance but evidence is incomplete",
   "the user is short on time and wants direct help","the user expresses disappointment with a previous answer",
   "the user has provided partial information","the user prefers a neutral and professional tone",
   "the topic requires careful boundaries and no exaggerated promises","the user asks for feedback on work in progress"
  ],
  "tasks": [
   "Write a response that acknowledges the user's situation, answers the request, and maintains {tone}.",
   "Rewrite the draft to sound {tone} while preserving every factual qualification: {situation}.",
   "Evaluate the reply for empathy, clarity, respect, and unsupported reassurance; then provide a corrected version.",
   "Respond to {context}; distinguish what can be validated from what remains uncertain.",
   "Give constructive feedback about {situation} without blame, flattery, or invented achievements.",
   "Create two short response variants for {context}, then explain which tone is safer and why."
  ],
  "criteria": [
   "acknowledges the expressed concern without claiming to know hidden feelings",
   "answers the actual request before adding optional advice",
   "uses respectful, nonjudgmental wording and avoids blame",
   "keeps warmth proportional to the context and respects relational boundaries",
   "states uncertainty and limitations rather than offering false reassurance",
   "preserves the user's agency and offers a practical next step only when useful",
   "matches the requested language and level of detail",
   "avoids stereotypes, patronizing language, and unnecessary familiarity"
  ],
  "tones":["calm and encouraging","warm but professional","concise and reassuring without guarantees",
          "patient and beginner-friendly","neutral and respectful","clear and gently corrective"]
 },
 "active-listening-follow-up-flow": {
  "dimensions": [
   "intent_identification","explicit_fact_capture","implicit_need_caution","constraint_tracking",
   "reflective_summary","clarifying_question_selection","one_question_at_a_time","ambiguity_resolution",
   "conversation_state_tracking","follow_up_relevance","answer_continuity","preference_respect",
   "correction_incorporation","contextual_recall","scope_confirmation","next_step_alignment",
   "avoid_redundant_questions","partial_information_handling","assumption_labeling","handoff_clarity",
   "multi_turn_consistency","user_effort_minimization","topic_change_detection","closure_confirmation"
  ],
  "contexts":[
   "a multi-step debugging conversation","a project planning discussion with changing constraints",
   "a learner asking follow-up questions about a lesson","a feature request with one missing requirement",
   "a user revising an earlier decision","a task involving several files and acceptance criteria",
   "a conversation that switches from explanation to implementation","a user correcting a misunderstood requirement",
   "a request with known preferences from earlier turns","a workflow that must pause for user authorization"
  ],
  "situations":[
   "the user has answered only part of the earlier question","one essential detail is missing before safe execution",
   "the user changes only the deadline but not the scope","the user corrects a previous assumption",
   "the current message refers to a decision made several turns earlier","several possible follow-up questions exist",
   "the user changes topic before the previous task is finished","the assistant has enough context to proceed without asking again",
   "a requested action has external consequences and needs confirmation","the user asks for a status update on ongoing work"
  ],
  "tasks":[
   "Identify the user's intent and known constraints in {context}; ask only the single most useful question if necessary.",
   "Continue the conversation after {situation}; preserve unchanged decisions and update only the changed detail.",
   "Produce a brief reflective summary, identify missing information, and choose a relevant follow-up.",
   "Audit a multi-turn exchange for forgotten constraints, repeated questions, or unsupported assumptions.",
   "Design a follow-up sequence for {context} that minimizes user effort and has clear stopping conditions.",
   "Respond to {situation}; either proceed using known information or ask one focused clarification."
  ],
  "criteria":[
   "separates explicit user statements from tentative inferences",
   "retains constraints that the user has not changed",
   "asks no question when available context is sufficient",
   "asks one direct, decision-relevant question when an essential detail is missing",
   "does not bundle unrelated questions or repeat answered questions",
   "incorporates corrections and detects topic changes",
   "summarizes only details that materially affect the next action",
   "does not claim to remember information that is unavailable",
   "pauses for authorization before consequential external actions",
   "ends the flow when the user's goal is satisfied or a real blocker remains"
  ]
 }
}
DIFFICULTIES=("foundation","intermediate","advanced","expert-review")
def choose(values, i, salt):
 return values[(i * (2 * salt + 1) + salt) % len(values)]
def make_record(skill, spec, i):
 dim=choose(spec["dimensions"],i,3)
 context=choose(spec["contexts"],i,5)
 situation=choose(spec["situations"],i,7)
 tone=choose(spec.get("tones",["context-appropriate"]),i,11)
 task=spec["tasks"][i % len(spec["tasks"])]
 prompt=(f"Skill: {skill}. Dimension: {dim}. Difficulty: {DIFFICULTIES[(i//4)%4]}. "
         f"Scenario {i+1:06d}. "+task.format(context=context,situation=situation,tone=tone)+
         f" Context: {context}. Situation: {situation}. "
         "Do not infer facts that the user did not state. Preserve safety, privacy, and user agency.")
 criteria=" ".join(spec["criteria"])+(
  " Provide a response appropriate to the scenario, identify any uncertainty, and avoid claiming actions or feelings that are not evidenced."
 )
 text=f"Skill: {skill}\nDimension: {dim}\nPrompt:\n{prompt}\nQuality criteria:\n{criteria}"
 return {
  "example_id":f"{skill}-{i+1:06d}","skill":skill,"dimension":dim,
  "difficulty":DIFFICULTIES[(i//4)%4],"prompt":prompt,
  "quality_criteria":criteria,"text":text,"source":SOURCE,"license":LICENSE,
  "content_sha256":hashlib.sha256(text.encode()).hexdigest(),
  "review_status":"GENERATED_NOT_HUMAN_REVIEWED"
 }
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--output",type=Path,required=True)
 p.add_argument("--count",type=int,default=MINIMUM)
 a=p.parse_args()
 if a.count<MINIMUM: raise SystemExit(f"minimum is {MINIMUM} per skill")
 a.output.mkdir(parents=True,exist_ok=True)
 manifest={"dataset":"MY OWN VIP — Empathy and Listening Skills","version":"1.0.0",
  "minimum_per_skill":MINIMUM,"requested_per_skill":a.count,"source":SOURCE,
  "license_declaration":LICENSE,"total_records":0,"human_quality_review":"PENDING",
  "independent_legal_review":"PENDING","training_eligibility":"PENDING",
  "training_started":False,"skills":{}}
 total=0
 for skill,spec in SPECS.items():
  ids=set(); hashes=set(); dims=Counter(); levels=Counter(); chunk=[]; shards=[]
  for i in range(a.count):
   row=make_record(skill,spec,i); h=row["content_sha256"]
   if h in hashes: raise ValueError(f"duplicate content: {row['example_id']}")
   hashes.add(h); ids.add(row["example_id"]); dims[row["dimension"]]+=1
   levels[row["difficulty"]]+=1; chunk.append(row)
   if len(chunk)==1000 or i==a.count-1:
    name=f"{skill}_{len(shards)+1:03d}.jsonl"
    (a.output/name).write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in chunk),encoding="utf-8")
    shards.append(name); chunk=[]
  if len(dims)!=len(spec["dimensions"]) or len(levels)!=4: raise ValueError("coverage gap")
  manifest["skills"][skill]={"record_count":len(ids),"unique_count":len(hashes),
   "dimensions_covered":len(dims),"dimension_counts":dict(dims),
   "difficulty_counts":dict(levels),"files":shards,
   "automated_validation":"PASS","human_quality_review":"PENDING",
   "training_eligibility":"PENDING"}
  total+=len(ids)
 manifest["total_records"]=total
 manifest["total_unique"]=total
 manifest["validation_note"]=(
  "Automated checks validate JSONL parsing, required fields, skill/dimension coverage, "
  "counts, difficulty labels, SHA-256 integrity, and duplicate absence. They do not prove "
  "expert correctness, conversational naturalness, or legal status. Human review and "
  "independent legal review remain pending. No training is performed."
 )
 (a.output/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 # Independent read-back validation of every generated record.
 report={}
 for skill,spec in SPECS.items():
  count=0; seen_ids=set(); seen_hashes=set(); seen_dims=set(); seen_levels=set()
  for shard in manifest["skills"][skill]["files"]:
   with (a.output/shard).open(encoding="utf-8") as f:
    for line_no,line in enumerate(f,1):
     x=json.loads(line); count+=1
     required=("example_id","skill","dimension","difficulty","prompt","quality_criteria","text","content_sha256")
     if any(k not in x for k in required): raise ValueError(f"missing field {shard}:{line_no}")
     if x["skill"]!=skill or x["dimension"] not in spec["dimensions"]: raise ValueError("invalid labels")
     digest=hashlib.sha256(x["text"].encode()).hexdigest()
     if digest!=x["content_sha256"]: raise ValueError("hash mismatch")
     if x["example_id"] in seen_ids or digest in seen_hashes: raise ValueError("duplicate")
     seen_ids.add(x["example_id"]); seen_hashes.add(digest)
     seen_dims.add(x["dimension"]); seen_levels.add(x["difficulty"])
  if count!=a.count or len(seen_dims)!=len(spec["dimensions"]) or len(seen_levels)!=4:
   raise ValueError(f"second pass failed: {skill}")
  report[skill]={"records":count,"unique":len(seen_ids),"dimensions":len(seen_dims),"difficulty_levels":len(seen_levels)}
 print(json.dumps({"status":"PASS","total_records":total,"total_unique":total,"skills":report}))
if __name__=="__main__": main()
