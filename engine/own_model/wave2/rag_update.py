"""Build a local, hash-pinned knowledge pack from explicitly approved JSONL docs."""
from __future__ import annotations
import argparse,hashlib,json,re
from pathlib import Path
def build(inputs,output):
 docs=[];seen=set()
 for path in inputs:
  for line in Path(path).read_text(encoding="utf-8").splitlines():
   if not line.strip():continue
   row=json.loads(line)
   if not all(isinstance(row.get(k),str) and row[k].strip() for k in ("source","version","license","text")):raise ValueError("RAG docs require source/version/license/text")
   text=re.sub(r"(?i)(?:api[_-]?key|token|password)\s*[:=]\s*\S+","[REDACTED]",row["text"])
   digest=hashlib.sha256(text.encode()).hexdigest()
   if digest in seen:continue
   seen.add(digest);docs.append({"source":row["source"],"version":row["version"],"license":row["license"],"sha256":digest,"text":text})
 out=Path(output);out.mkdir(parents=True,exist_ok=True)
 (out/"knowledge-pack.json").write_text(json.dumps({"format":1,"documents":docs},ensure_ascii=False,indent=2)+"\n")
 manifest={"document_count":len(docs),"sha256":hashlib.sha256((out/"knowledge-pack.json").read_bytes()).hexdigest(),"sources":sorted({x["source"] for x in docs})}
 (out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n");return manifest
def main():
 p=argparse.ArgumentParser();p.add_argument("--input",action="append",required=True);p.add_argument("--output",required=True);a=p.parse_args();print(json.dumps(build(a.input,a.output)));return 0
if __name__=="__main__":raise SystemExit(main())
