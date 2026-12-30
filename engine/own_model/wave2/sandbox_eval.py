"""Execute candidate Python/JS tests in a disposable Docker container (no network)."""
from __future__ import annotations
import argparse, json, re, subprocess, tempfile
from pathlib import Path
SAFE=re.compile(r"^[A-Za-z0-9_./-]+$")
def run(files,language="python",timeout=20):
 if not files: raise ValueError("empty candidate")
 for name,content in files.items():
  p=Path(name)
  if p.is_absolute() or ".." in p.parts or not SAFE.fullmatch(name) or not isinstance(content,str): raise ValueError("unsafe path or invalid content")
  if re.search(r"(?i)\b(TODO|FIXME)\b|(?:^|:)\s*pass\s*(?:#.*)?$|^\s*\.\.\.\s*$",content,re.M): raise ValueError(f"placeholder rejected: {name}")
 with tempfile.TemporaryDirectory(prefix="ownmodel-eval-") as d:
  root=Path(d)
  for name,content in files.items():
   dest=root/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(content,encoding="utf-8")
  root.chmod(0o755)
  for item in root.rglob("*"):
   item.chmod(0o755 if item.is_dir() else 0o644)
  if language=="python": cmd=["python","-I","-m","unittest","discover","-v"]
  elif language=="javascript": cmd=["node","--test"]
  else: raise ValueError("only python/javascript test harnesses are enabled")
  image="python:3.11-slim" if language=="python" else "node:22-alpine"
  docker=["docker","run","--rm","--network=none","--read-only","--cap-drop=ALL","--security-opt=no-new-privileges","--pids-limit=64","--memory=512m","--cpus=1","--tmpfs","/tmp:rw,noexec,nosuid,size=64m","--mount",f"type=bind,src={root},dst=/work,readonly","--workdir","/work",image,*cmd]
  try:r=subprocess.run(docker,capture_output=True,text=True,timeout=timeout)
  except FileNotFoundError as e: raise RuntimeError("Docker is required; refusing unsandboxed execution") from e
  except subprocess.TimeoutExpired: return {"passed":False,"reason":"timeout","timeout_seconds":timeout}
  return {"passed":r.returncode==0,"returncode":r.returncode,"stdout":r.stdout[-6000:],"stderr":r.stderr[-6000:],"sandbox":"docker-network-disabled-readonly"}
def main():
 p=argparse.ArgumentParser();p.add_argument("--files-json",required=True);p.add_argument("--language",choices=["python","javascript"],default="python");p.add_argument("--timeout",type=int,default=20);p.add_argument("--output",required=True)
 a=p.parse_args();r=run(json.loads(Path(a.files_json).read_text()),a.language,a.timeout);Path(a.output).write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r));return 0 if r["passed"] else 1
if __name__=="__main__":raise SystemExit(main())
