"""Deterministic 25/35/40 staged sampler with bounded replay."""
from __future__ import annotations
import argparse, json, random
from pathlib import Path
STAGES={"stage1":.25,"stage2":.35,"stage3":.40}
def load(path):
 rows=[json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
 if not rows: raise ValueError(f"empty corpus: {path}")
 return rows
def mix(paths, replay_path, output, count, seed=2026, replay_fraction=.10):
 if set(paths)!=set(STAGES): raise ValueError("all three stages are required")
 if not 0<=replay_fraction<=.25: raise ValueError("replay fraction must be 0..0.25")
 pools={k:load(v) for k,v in paths.items()}; replay=load(replay_path) if replay_path else []
 rng=random.Random(seed); out=[]; quotas={k:round(count*v) for k,v in STAGES.items()}
 quotas["stage3"]+=count-sum(quotas.values())
 for stage,n in quotas.items():
  for _ in range(n):
   row=dict(rng.choice(pools[stage])); row["curriculum_stage"]=stage; out.append(row)
 replay_n=min(len(replay),round(count*replay_fraction))
 for row in rng.sample(replay,replay_n) if replay_n else []:
  x=dict(row); x["curriculum_stage"]="replay"; out.append(x)
 rng.shuffle(out); Path(output).parent.mkdir(parents=True,exist_ok=True)
 Path(output).write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in out),encoding="utf-8")
 return {"stage_quotas":quotas,"replay_records":replay_n,"total":len(out),"seed":seed}
def main():
 p=argparse.ArgumentParser();p.add_argument("--stage1",required=True);p.add_argument("--stage2",required=True);p.add_argument("--stage3",required=True);p.add_argument("--replay");p.add_argument("--output",required=True);p.add_argument("--count",type=int,required=True);p.add_argument("--seed",type=int,default=2026)
 a=p.parse_args();r=mix({"stage1":a.stage1,"stage2":a.stage2,"stage3":a.stage3},a.replay,a.output,a.count,a.seed);print(json.dumps(r));return 0
if __name__=="__main__":raise SystemExit(main())
