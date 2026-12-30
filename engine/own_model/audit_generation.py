"""Audit tokenizer round-trip, prompt slicing, EOS stop and syntax without executing code."""
from __future__ import annotations
import argparse, ast, json, shutil, subprocess, tempfile, time
from pathlib import Path
import torch
from .inference import load_owned_model

CASES = {
 "en":"Build a local network dashboard.",
 "ur":"محفوظ نیٹ ورک کی نگرانی کا ڈیش بورڈ بنائیں۔",
 "roman_ur":"Mujhe offline network monitor banana hai.",
 "code":"def add(a, b):\n    return a + b\nconst answer = add(2, 3);",
 "mixed":"Python mein function banao: def jama(a, b): return a + b",
}

@torch.inference_mode()
def trace_greedy(model, tokenizer, prompt, limit):
    device=next(model.parameters()).device
    ids=tokenizer.encode(prompt)
    if ids and ids[-1]==tokenizer.eos_id: ids=ids[:-1]
    if not ids: ids=[tokenizer.bos_id]
    context=int(model.config["context_length"]); history=list(ids[-context:]); output=list(ids)
    cache=None; eos=False
    for _ in range(limit):
        if cache is None or cache[0][0].shape[2]>=context:
            x=torch.tensor([history[-context:]],dtype=torch.long,device=device)
            logits,_,cache=model(x,use_cache=True)
        else:
            x=torch.tensor([[history[-1]]],dtype=torch.long,device=device)
            logits,_,cache=model(x,past_key_values=cache,use_cache=True)
        token=int(torch.argmax(logits[:,-1,:],dim=-1).item())
        output.append(token); history.append(token)
        if token==int(tokenizer.eos_id): eos=True; break
    decoded=tokenizer.decode(output)
    return decoded, {"generated_tokens":len(output)-len(ids),"eos_id":int(tokenizer.eos_id),
      "stopped_on_eos":eos,"prompt_echo_exact":decoded.startswith(prompt)}

def check_syntax(language, source):
    language=language.casefold()
    if language=="python":
        try: ast.parse(source); return {"status":"pass","method":"ast.parse"}
        except SyntaxError as e: return {"status":"fail","method":"ast.parse","error":f"{e.msg} line {e.lineno}"}
    if language in {"javascript","js"} and shutil.which("node"):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"candidate.js"; p.write_text(source,encoding="utf-8")
            r=subprocess.run(["node","--check",str(p)],capture_output=True,text=True,timeout=10)
        return {"status":"pass" if r.returncode==0 else "fail","method":"node --check only","error":r.stderr[-1000:] or None}
    return {"status":"not_run","method":"no syntax checker configured"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model-dir",type=Path,required=True)
    p.add_argument("--prompts",type=Path,default=Path(__file__).parent/"benchmarks/generation_audit_prompts.jsonl")
    p.add_argument("--output",type=Path,default=Path("generation-audit.json"))
    p.add_argument("--max-new-tokens",type=int,default=96)
    p.add_argument("--device",choices=("cpu","cuda"),default="cpu")
    p.add_argument("--quantize-cpu",action="store_true")
    a=p.parse_args()
    if not 1<=a.max_new_tokens<=512: p.error("max-new-tokens must be 1..512")
    model,tok,manifest=load_owned_model(a.model_dir,a.device,quantize=a.quantize_cpu)
    roundtrip={}
    for key,value in CASES.items():
        decoded=tok.decode(tok.encode(value,add_special_tokens=False))
        roundtrip[key]={"pass":decoded==value,"decoded_matches_exactly":decoded==value}
    rows=[]
    for n,line in enumerate(a.prompts.read_text(encoding="utf-8").splitlines(),1):
        if not line.strip(): continue
        item=json.loads(line); prompt=item["prompt"]; started=time.perf_counter()
        full,trace=trace_greedy(model,tok,prompt,a.max_new_tokens)
        completion=full[len(prompt):] if full.startswith(prompt) else full
        rows.append({"line":n,"locale":item.get("locale","unspecified"),"language":item.get("language","text"),
          "completion_preview":completion[:1000],"syntax":check_syntax(item.get("language","text"),completion),
          "latency_ms":round((time.perf_counter()-started)*1000,2),**trace})
    statuses=[r["syntax"]["status"] for r in rows]
    report={"version":1,"checkpoint_sha256":manifest.get("checkpoint",{}).get("sha256"),
      "tokenizer":manifest.get("tokenizer"),"context_length":manifest.get("model_config",{}).get("context_length"),
      "round_trip":roundtrip,"round_trip_passed":sum(x["pass"] for x in roundtrip.values()),
      "round_trip_total":len(roundtrip),"generation_cases":len(rows),
      "prompt_echo_cases":sum(r["prompt_echo_exact"] for r in rows),
      "eos_stopped_cases":sum(r["stopped_on_eos"] for r in rows),
      "syntax_passed":statuses.count("pass"),"syntax_failed":statuses.count("fail"),
      "syntax_not_run":statuses.count("not_run"),"results":rows,
      "note":"Round-trip/harness/EOS checks isolate pipeline defects. Passing them does not prove model quality. Generated code is syntax-checked only, never executed."}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:report[k] for k in ("round_trip_passed","round_trip_total","generation_cases","prompt_echo_cases","eos_stopped_cases","syntax_passed","syntax_failed","syntax_not_run")},indent=2))
    return 0
if __name__=="__main__": raise SystemExit(main())
