"""Invoke the existing original-model trainer with a real staged mixed corpus."""
from __future__ import annotations
import argparse,sys,tempfile
from pathlib import Path
from .curriculum import mix
from .. import train
def main():
 p=argparse.ArgumentParser(add_help=False)
 p.add_argument("--stage1-data",required=True);p.add_argument("--stage2-data",required=True);p.add_argument("--stage3-data",required=True)
 p.add_argument("--replay-data");p.add_argument("--curriculum-examples",type=int,required=True);p.add_argument("--curriculum-seed",type=int,default=2026)
 opts,remaining=p.parse_known_args()
 if "--data" in remaining: raise SystemExit("Do not pass --data; staged inputs own the training corpus.")
 replay_fraction=.10
 fresh_count=max(1,round(opts.curriculum_examples*(1-replay_fraction)))
 with tempfile.TemporaryDirectory(prefix="wave2-curriculum-") as tmp:
  mixed=Path(tmp)/"mixed.jsonl"
  report=mix({"stage1":opts.stage1_data,"stage2":opts.stage2_data,"stage3":opts.stage3_data},opts.replay_data,mixed,fresh_count,opts.curriculum_seed,replay_fraction=0.0)
  # Replay is appended as a separately capped pool, retaining the 25/35/40 fresh-data proportions.
  if opts.replay_data:
   import json,random
   replay=[json.loads(x) for x in Path(opts.replay_data).read_text(encoding="utf-8").splitlines() if x.strip()]
   take=min(len(replay),opts.curriculum_examples-fresh_count)
   rng=random.Random(opts.curriculum_seed+1)
   with mixed.open("a",encoding="utf-8") as out:
    for row in rng.sample(replay,take): out.write(json.dumps({**row,"curriculum_stage":"replay"},ensure_ascii=False)+"\n")
   report["replay_records"]=take;report["total"]+=take
  print("WAVE2_CURRICULUM",report)
  sys.argv=["own_model.train","--data",str(mixed),*remaining]
  return train.main()
if __name__=="__main__":raise SystemExit(main())
