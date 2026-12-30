"""Exact, MinHash-like near-duplicate and n-gram evaluation contamination gate."""
from __future__ import annotations
import argparse, hashlib, json, re
from pathlib import Path
def norm(s): return " ".join(re.findall(r"\w+|[^\w\s]",s.casefold(),re.UNICODE))
def shingles(s,n=5):
 t=norm(s).split()
 if len(t)<n: return { " ".join(t) } if t else set()
 return {" ".join(t[i:i+n]) for i in range(len(t)-n+1)}
def signature(tokens,permutations=96):
 if not tokens:return tuple()
 result=[]
 for seed in range(permutations):
  result.append(min(int.from_bytes(hashlib.blake2b((str(seed)+"|"+x).encode(),digest_size=8).digest(),"big") for x in tokens))
 return tuple(result)
def estimate(a,b):
 if not a or not b:return 0.0
 return sum(x==y for x,y in zip(a,b))/min(len(a),len(b))
def check(train_path,eval_path,threshold=.80,ngram=8):
 train=[json.loads(x) for x in Path(train_path).read_text().splitlines() if x.strip()]
 tests=[json.loads(x) for x in Path(eval_path).read_text().splitlines() if x.strip()]
 exact={hashlib.sha256(norm(x["text"]).encode()).hexdigest() for x in train}
 train_sh=[shingles(x["text"],5) for x in train]
 rows=[]; failed=0
 for item in tests:
  text=item["text"]; digest=hashlib.sha256(norm(text).encode()).hexdigest()
  ss=shingles(text,5); best=max((estimate(signature(ss),signature(t)) for t in train_sh),default=0)
  # strict contiguous token n-gram check
  toks=norm(text).split(); grams={" ".join(toks[i:i+ngram]) for i in range(max(0,len(toks)-ngram+1))}
  contaminated=digest in exact or any(grams.intersection({" ".join(norm(x["text"]).split()[i:i+ngram]) for i in range(max(0,len(norm(x["text"]).split())-ngram+1))}) for x in train)
  near=best>=threshold
  failed+=bool(contaminated or near)
  rows.append({"id":item.get("id"),"exact_or_ngram":contaminated,"minhash_estimate":round(best,4),"near_duplicate":near})
 return {"passed":failed==0,"train_records":len(train),"eval_records":len(tests),"contaminated":sum(x["exact_or_ngram"] for x in rows),"near_duplicates":sum(x["near_duplicate"] for x in rows),"threshold":threshold,"results":rows}
def main():
 p=argparse.ArgumentParser();p.add_argument("--train",required=True);p.add_argument("--eval",required=True);p.add_argument("--output",required=True);p.add_argument("--threshold",type=float,default=.8)
 a=p.parse_args();r=check(a.train,a.eval,a.threshold);Path(a.output).write_text(json.dumps(r,indent=2)+"\n");print(json.dumps({k:v for k,v in r.items() if k!="results"}));return 0 if r["passed"] else 1
if __name__=="__main__":raise SystemExit(main())
