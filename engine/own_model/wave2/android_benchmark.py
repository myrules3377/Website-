"""Measure a locally installed Android engine with adb; no cloud inference."""
from __future__ import annotations
import argparse,json,subprocess,time
from pathlib import Path
def adb(*args,timeout=30):
 r=subprocess.run(["adb",*args],capture_output=True,text=True,timeout=timeout)
 if r.returncode:raise RuntimeError(r.stderr.strip() or "adb command failed")
 return r.stdout.strip()
def main():
 p=argparse.ArgumentParser();p.add_argument("--package",required=True);p.add_argument("--output",required=True);p.add_argument("--iterations",type=int,default=10);p.add_argument("--prompt-file",required=True)
 a=p.parse_args();prompt=Path(a.prompt_file).read_text(encoding="utf-8")
 if not prompt.strip():raise SystemExit("empty benchmark prompt")
 mode=adb("shell","settings","get","global","airplane_mode_on")
 if mode.strip()!="1": raise SystemExit("Enable airplane mode manually before running this benchmark; script will not change device connectivity settings.")
 rows=[]
 try:
  for i in range(a.iterations):
   start=time.perf_counter();adb("shell","am","force-stop",a.package);adb("shell","monkey","-p",a.package,"1")
   time.sleep(2);mem=adb("shell","dumpsys","meminfo",a.package);thermal=adb("shell","dumpsys","thermalservice")
   rows.append({"iteration":i+1,"cold_start_ms":round((time.perf_counter()-start)*1000,2),"meminfo":mem[:12000],"thermal":thermal[:4000]})
 finally: adb("shell","cmd","connectivity","airplane-mode","disable")
 report={"package":a.package,"airplane_mode_during_test":True,"network_calls_observed":None,"inference_latency_ms":None,"tokens_per_second":None,"iterations":rows,"note":"App-launch/memory/thermal collection only. Connect a benchmark-instrumented local runtime to report inference latency and token throughput; unknown metrics are deliberately null."}
 Path(a.output).write_text(json.dumps(report,indent=2)+"\n");print(json.dumps({"iterations":len(rows),"latency_measured":False,"network_calls_observed":None}));return 0
if __name__=="__main__":raise SystemExit(main())
