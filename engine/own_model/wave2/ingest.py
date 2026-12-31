"""Offline importer for already-downloaded, explicitly licensed JSONL shards."""
from __future__ import annotations
import argparse, hashlib, json, re
from collections import Counter
from pathlib import Path

SECRET = [
 re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
 re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b"),
 re.compile(r"(?i)(?:password|api[_-]?key|access[_-]?token|secret)\s*[:=]\s*\S{12,}"),
]
REQUIRED={"source_id","source_url","revision","license","attribution","text","rights_evidence_url","rights_review","safety"}
def sha(text): return hashlib.sha256(text.encode("utf-8")).hexdigest()
def ingest(paths, quotas, allowed_licenses, report_path):
    accepted=[]; counts=Counter(); dropped=Counter(); hashes=set()
    for source_id,path in paths.items():
        quota=int(quotas.get(source_id,0))
        if quota<=0: dropped["missing_or_zero_quota"]+=1; continue
        for line_no,line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(),1):
            if not line.strip(): continue
            try: row=json.loads(line)
            except json.JSONDecodeError: dropped["invalid_json"]+=1; continue
            if not isinstance(row,dict) or not REQUIRED.issubset(row): dropped["missing_provenance_or_text"]+=1; continue
            if row["source_id"]!=source_id: dropped["source_id_mismatch"]+=1; continue
            if row["license"] not in allowed_licenses: dropped["license_not_allowlisted"]+=1; continue
            review=row["rights_review"]; safety=row["safety"]
            if not isinstance(review,dict) or review.get("status")!="approved" or not review.get("review_reference") or not review.get("reviewed_at"): dropped["rights_review_missing_or_pending"]+=1; continue
            if not isinstance(safety,dict) or safety.get("secrets_scrubbed") is not True or safety.get("pii_reviewed") is not True: dropped["secret_or_pii_review_incomplete"]+=1; continue
            if not row["source_url"].startswith("https://") or not row["rights_evidence_url"].startswith("https://"): dropped["invalid_provenance_url"]+=1; continue
            if not all(isinstance(row[k],str) and row[k].strip() for k in ("source_id","source_url","revision","license","attribution","text","rights_evidence_url")): dropped["empty_required_field"]+=1; continue
            text=row["text"]
            if len(text.encode("utf-8"))>200_000: dropped["record_too_large"]+=1; continue
            if any(p.search(text) for p in SECRET): dropped["secret_or_credential"]+=1; continue
            digest=sha(text)
            if digest in hashes: dropped["exact_duplicate"]+=1; continue
            if counts[source_id]>=quota: dropped["source_quota_exceeded"]+=1; continue
            hashes.add(digest); counts[source_id]+=1
            accepted.append({**row,"content_sha256":digest})
    report={"accepted":len(accepted),"accepted_by_source":dict(counts),"drop_reasons":dict(dropped),
      "quota_by_source":quotas,"source_count":len(paths),"target_100k_met":len(accepted)>=100000,
      "policy":"Only pre-downloaded records with exact allowlisted licence strings and attribution. This tool does not verify legal claims or fetch content."}
    Path(report_path).write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return accepted,report
def main():
    p=argparse.ArgumentParser(); p.add_argument("--input",action="append",required=True,help="source_id=path.jsonl")
    p.add_argument("--quota",action="append",required=True,help="source_id=count")
    p.add_argument("--allow-license",action="append",required=True); p.add_argument("--output",type=Path,required=True); p.add_argument("--report",type=Path,required=True)
    a=p.parse_args(); paths=dict(x.split("=",1) for x in a.input); quotas={k:int(v) for k,v in (x.split("=",1) for x in a.quota)}
    rows,report=ingest(paths,quotas,set(a.allow_license),a.report); a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rows),encoding="utf-8")
    print(json.dumps(report,indent=2)); return 0 if report["accepted"] else 2
if __name__=="__main__": raise SystemExit(main())
