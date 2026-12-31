"""Fail-closed verifier for a real, provenance-backed 100k training corpus."""
from __future__ import annotations
import argparse, hashlib, json
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

REQUIRED={"source_id","source_url","revision","license","attribution","text","content_sha256","rights_evidence_url","rights_review","safety"}
def load_jsonl(path):
    if not path.exists():
        return []
    rows=[]
    for n,line in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
        if not line.strip(): continue
        try: row=json.loads(line)
        except json.JSONDecodeError as exc: raise ValueError(f"{path}:{n}: invalid JSON") from exc
        if not isinstance(row,dict): raise ValueError(f"{path}:{n}: expected object")
        rows.append(row)
    return rows
def https_url(v):
    u=urlparse(v if isinstance(v,str) else "")
    return u.scheme=="https" and bool(u.netloc)
def verify(root,quota_file,minimum=100000):
    quotas=json.loads(Path(quota_file).read_text(encoding="utf-8"))["source_quotas"]
    splits={s:load_jsonl(Path(root)/f"{s}.jsonl") for s in ("train","validation","test")}
    errors=[]; hashes={s:set() for s in splits}; counts=Counter()
    for split,rows in splits.items():
        if not rows: errors.append(f"{split}: empty split")
        for i,row in enumerate(rows,1):
            tag=f"{split}:{i}"; missing=REQUIRED-row.keys()
            if missing: errors.append(f"{tag}: missing {','.join(sorted(missing))}"); continue
            sid=str(row["source_id"])
            if sid not in quotas: errors.append(f"{tag}: unknown source_id {sid}"); continue
            fields=("source_url","revision","license","attribution","text","content_sha256","rights_evidence_url")
            if not all(isinstance(row[k],str) and row[k].strip() for k in fields):
                errors.append(f"{tag}: empty/non-string provenance or content"); continue
            if not https_url(row["source_url"]) or not https_url(row["rights_evidence_url"]):
                errors.append(f"{tag}: HTTPS source and rights evidence URLs required"); continue
            review=row["rights_review"]
            if not isinstance(review,dict) or review.get("status")!="approved" or not review.get("review_reference") or not review.get("reviewed_at"):
                errors.append(f"{tag}: recorded human rights approval missing"); continue
            safety=row["safety"]
            if not isinstance(safety,dict) or safety.get("secrets_scrubbed") is not True or safety.get("pii_reviewed") is not True:
                errors.append(f"{tag}: secret and PII review flags required"); continue
            digest=hashlib.sha256(row["text"].encode("utf-8")).hexdigest()
            if row["content_sha256"]!=digest: errors.append(f"{tag}: content_sha256 mismatch"); continue
            if digest in hashes[split]: errors.append(f"{tag}: duplicate within {split}"); continue
            hashes[split].add(digest)
            if split=="train": counts[sid]+=1
    overlap=hashes["train"]&(hashes["validation"]|hashes["test"])
    if overlap: errors.append(f"exact train/evaluation overlap: {len(overlap)}")
    if len(splits["train"])<minimum: errors.append(f"train target not met: {len(splits['train'])}/{minimum}")
    if set(counts)!=set(quotas): errors.append("train must contain all configured source IDs")
    for sid,q in quotas.items():
        if counts[sid]<int(q): errors.append(f"source {sid} quota not met: {counts[sid]}/{q}")
    return {"passed":not errors,"train_records":len(splits["train"]),"validation_records":len(splits["validation"]),"test_records":len(splits["test"]),"unique_train_records":len(hashes["train"]),"train_by_source":dict(sorted(counts.items())),"exact_train_eval_overlap":len(overlap),"errors":errors,"rights_review_note":"Metadata presence is checked; this tool does not independently establish copyright or grant training rights."}
def main():
    p=argparse.ArgumentParser();p.add_argument("--data-dir",required=True,type=Path);p.add_argument("--quotas",required=True,type=Path);p.add_argument("--minimum",type=int,default=100000);p.add_argument("--report",required=True,type=Path);a=p.parse_args()
    r=verify(a.data_dir,a.quotas,a.minimum);a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8");print(json.dumps(r,indent=2));return 0 if r["passed"] else 2
if __name__=="__main__": raise SystemExit(main())
