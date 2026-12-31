"""Separate byte/BPE round-trip, stop-token, prompt slicing and sandbox causes."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from ..tokenizer import ByteTokenizer,ByteBPETokenizer
from .sandbox_eval import run
CASES={"english":"def add(a,b):\n return a+b\n","urdu":"محفوظ کوڈ","roman_urdu":"mera function test","code":"const x = 1;"}
def audit():
 result={}
 for cls in (ByteTokenizer,ByteBPETokenizer):
  tok=cls() if cls is ByteTokenizer else cls.train(CASES.values(),num_merges=20)
  result[cls.__name__]={k:{"round_trip":tok.decode(tok.encode(v))==v,"encoded_tokens":len(tok.encode(v))} for k,v in CASES.items()}
  result[cls.__name__]["eos_id"]=tok.eos_id
  result[cls.__name__]["prompt_completion_slice"]=tok.decode(tok.encode("PROMPT")+tok.encode("ANSWER",add_special_tokens=False))[len("PROMPT"):]=="ANSWER"
 return result
def main():
 p=argparse.ArgumentParser();p.add_argument("--output",required=True);p.add_argument("--run-sandbox-smoke",action="store_true")
 a=p.parse_args();r={"tokenizer_harness":audit(),"sandbox_smoke":None}
 if a.run_sandbox_smoke:
  r["sandbox_smoke"]=run({"test_candidate.py":"def add(a,b): return a+b\n\ndef test_add(): assert add(2,3)==5\n"})
 Path(a.output).write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n")
 print(json.dumps(r,ensure_ascii=False,indent=2))
 return 0 if all(x["round_trip"] for v in r["tokenizer_harness"].values() for x in v.values() if isinstance(x,dict)) and (not a.run_sandbox_smoke or r["sandbox_smoke"]["passed"]) else 1
if __name__=="__main__":raise SystemExit(main())
