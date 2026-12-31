"""Reference-model DPO step for licensed, verified preference pairs."""
from __future__ import annotations
import argparse,json
from pathlib import Path
import torch
import torch.nn.functional as F
from ..inference import load_owned_model
def sequence_logps(model,ids,completion_mask):
 logits,_=model(ids[:,:-1]); targets=ids[:,1:]
 per=F.log_softmax(logits.float(),dim=-1).gather(-1,targets.unsqueeze(-1)).squeeze(-1)
 return (per*completion_mask[:,1:]).sum(-1)
def dpo_step(policy,reference,optimizer,batch,beta=.1):
 ids=batch["input_ids"];mask=batch["attention_mask"]
 with torch.no_grad():
  r_ch=sequence_logps(reference,ids["chosen"],mask["chosen"]);r_rj=sequence_logps(reference,ids["rejected"],mask["rejected"])
 p_ch=sequence_logps(policy,ids["chosen"],mask["chosen"]);p_rj=sequence_logps(policy,ids["rejected"],mask["rejected"])
 logits=beta*((p_ch-p_rj)-(r_ch-r_rj))
 loss=-F.logsigmoid(logits).mean()
 optimizer.zero_grad(set_to_none=True);loss.backward();torch.nn.utils.clip_grad_norm_(policy.parameters(),1.0);optimizer.step()
 return {"loss":float(loss.detach()),"preference_accuracy":float((logits>0).float().mean().detach())}
def main():
 p=argparse.ArgumentParser();p.add_argument("--policy-dir",required=True,type=Path);p.add_argument("--reference-dir",required=True,type=Path);p.add_argument("--pairs",required=True,type=Path);p.add_argument("--output",required=True,type=Path);p.add_argument("--steps",type=int,default=100);p.add_argument("--beta",type=float,default=.1);p.add_argument("--lr",type=float,default=1e-6)
 a=p.parse_args()
 rows=[json.loads(x) for x in a.pairs.read_text().splitlines() if x.strip()]
 if not rows or any(not all(k in x for k in ("prompt","chosen","rejected","source","license","chosen_test_passed","rejected_test_passed")) for x in rows): raise SystemExit("Preference records require provenance and test outcomes")
 if any(x["chosen_test_passed"] is not True or x["rejected_test_passed"] is not False for x in rows): raise SystemExit("DPO pairs must be verified pass vs verified fail")
 policy,tok,_=load_owned_model(a.policy_dir);reference,rtok,_=load_owned_model(a.reference_dir)
 if tok.to_dict()!=rtok.to_dict(): raise SystemExit("policy/reference tokenizer mismatch")
 def enc(text): return tok.encode(text)[:tok.count_tokens(text)]
 def batch_for(row,key):
  prompt_ids=tok.encode(row["prompt"])
  full_ids=tok.encode(row["prompt"]+row[key])
  completion_start=max(1,len(prompt_ids)-1)
  mask=[0]*min(completion_start,len(full_ids))+[1]*max(0,len(full_ids)-completion_start)
  return full_ids,mask
 device=next(policy.parameters()).device;optimizer=torch.optim.AdamW(policy.parameters(),lr=a.lr);history=[]
 for step in range(a.steps):
  row=rows[step%len(rows)];chosen,chosen_mask=batch_for(row,"chosen");rejected,rejected_mask=batch_for(row,"rejected");width=max(len(chosen),len(rejected))
  def pad(x,value=tok.pad_id):return x+[value]*(width-len(x))
  c=torch.tensor([pad(chosen)],device=device);r=torch.tensor([pad(rejected)],device=device)
  cm=torch.tensor([pad(chosen_mask,0)],device=device);rm=torch.tensor([pad(rejected_mask,0)],device=device)
  history.append(dpo_step(policy,reference,optimizer,{"input_ids":{"chosen":c,"rejected":r},"attention_mask":{"chosen":cm,"rejected":rm}},a.beta))
 a.output.mkdir(parents=True,exist_ok=True);torch.save({"model_state":policy.state_dict(),"config":policy.config},a.output/"dpo-policy-state.pt")
 (a.output/"dpo-report.json").write_text(json.dumps({"steps":a.steps,"beta":a.beta,"mean_loss":sum(x["loss"] for x in history)/len(history),"mean_preference_accuracy":sum(x["preference_accuracy"] for x in history)/len(history),"pairs":len(rows)},indent=2)+"\n")
if __name__=="__main__":main()
