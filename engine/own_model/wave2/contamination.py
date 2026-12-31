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
 train_tokens=[norm(x["text"]).split() for x in train]
 train_sh=[shingles(x["text"],5) for x in train]
 signatures=[signature(x) for x in train_sh]
 # Locality-sensitive buckets avoid comparing every evaluation item to all 100k records.
 bands=12; rows=max(1,96//bands); buckets={}
 for index,sig in enumerate(signatures):
  for band in range(bands):
   key=(band,sig[band*rows:(band+1)*rows])
   buckets.setdefault(key,set()).add(index)
 ngram_index={}
 for index,tokens in enumerate(train_tokens):
  for pos in range(max(0,len(tokens)-ngram+1)):
   ngram_index.setdefault(" ".join(tokens[pos:pos+ngram]),set()).add(index)
 rows_out=[]; failed=0
 for item in tests:
  text=item["text"]; digest=hashlib.sha256(norm(text).encode()).hexdigest()
  ss=shingles(text,5); sig=signature(ss); candidates=set()
  for band in range(bands): candidates.update(buckets.get((band,sig[band*rows:(band+1)*rows]),()))
  best=max((estimate(sig,signatures[i]) for i in candidates),default=0)
  toks=norm(text).split(); grams={" ".join(toks[i:i+ngram]) for i in range(max(0,len(toks)-ngram+1))}
  contaminated=digest in exact or any(ngram_index.get(g) for g in grams)
  near=best>=threshold
  failed+=bool(contaminated or near)
  rows_out.append({"id":item.get("id"),"exact_or_ngram":contaminated,"minhash_estimate":round(best,4),"near_duplicate":near,"candidate_count":len(candidates)})
 return {"passed":failed==0,"train_records":len(train),"eval_records":len(tests),"contaminated":sum(x["exact_or_ngram"] for x in rows_out),"near_duplicates":sum(x["near_duplicate"] for x in rows_out),"threshold":threshold,"results":rows_out}

def main():
 p=argparse.ArgumentParser();p.add_argument("--train",required=True);p.add_argument("--eval",required=True);p.add_argument("--output",required=True);p.add_argument("--threshold",type=float,default=.8)
 a=p.parse_args();r=check(a.train,a.eval,a.threshold);out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,indent=2)+"\n");print(json.dumps({k:v for k,v in r.items() if k!="results"}));return 0 if r["passed"] else 1
if __name__=="__main__":raise SystemExit(main())
