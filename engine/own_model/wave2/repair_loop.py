"""Rejection-sampled repair orchestrator for pre-generated candidate patches.

Candidates are model outputs supplied as JSONL. Each is checked for placeholders,
then executed in an isolated no-network Docker sandbox. Only verified candidates
are emitted as accepted training pairs; source and licence metadata are mandatory.
"""
from __future__ import annotations
import argparse,json
from pathlib import Path
from .sandbox_eval import run
REQUIRED={"hypothesis","falsification","files","tests","source","license","prompt"}
def main():
 p=argparse.ArgumentParser();p.add_argument("--candidates",required=True);p.add_argument("--report",required=True);p.add_argument("--accepted-jsonl",required=True);p.add_argument("--max-attempts",type=int,default=5);a=p.parse_args()
 rows=[json.loads(x) for x in Path(a.candidates).read_text(encoding="utf-8").splitlines() if x.strip()]
 attempts=[];accepted=[];failed_by_prompt={}
 for index,row in enumerate(rows[:a.max_attempts],1):
  missing=REQUIRED-set(row)
  if missing: attempts.append({"attempt":index,"status":"rejected","reason":"missing_fields","fields":sorted(missing)});continue
  if not all(isinstance(row[k],str) and row[k].strip() for k in ("hypothesis","falsification","source","license","prompt")) or not isinstance(row["files"],dict) or not isinstance(row["tests"],dict):
   attempts.append({"attempt":index,"status":"rejected","reason":"invalid_schema"});continue
  files={**row["files"],**row["tests"]}
  try: result=run(files,language=row.get("language","python"),timeout=int(row.get("timeout_seconds",20)))
  except (ValueError,RuntimeError) as exc:
   attempts.append({"attempt":index,"status":"rejected","reason":"sandbox_preflight","detail":str(exc)});continue
  status="verified_pass" if result["passed"] else "verified_fail"
  attempts.append({"attempt":index,"status":status,"hypothesis":row["hypothesis"],"falsification":row["falsification"],"test":result})
  key=row["prompt"]
  if result["passed"]:
   prior=failed_by_prompt.get(key)
   if prior:
    accepted.append({"prompt":key,"chosen":json.dumps(row["files"],ensure_ascii=False),
      "rejected":json.dumps(prior["files"],ensure_ascii=False),"source":row["source"],"license":row["license"],
      "chosen_test_passed":True,"rejected_test_passed":False})
    break
  else:
   failed_by_prompt[key]={"files":row["files"],"source":row["source"],"license":row["license"]}
 report={"attempts":attempts,"accepted_candidate_found":any(x["status"]=="verified_pass" for x in attempts),"candidate_count":len(attempts),"verified_preference_pairs":len(accepted),"note":"This orchestrator verifies supplied candidate attempts. It does not itself generate model hypotheses or patches."}
 Path(a.report).write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
 Path(a.accepted_jsonl).write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in accepted),encoding="utf-8")
 return 0 if report["accepted_candidate_found"] else 1
if __name__=="__main__":raise SystemExit(main())
