import json,tempfile,unittest
from pathlib import Path
from .ingest import ingest
from .contamination import check
from .curriculum import mix
from .sandbox_eval import run
class Wave2Tests(unittest.TestCase):
 def setUp(self): self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
 def tearDown(self): self.tmp.cleanup()
 def write(self,name,rows):
  p=self.root/name;p.write_text("".join(json.dumps(x)+"\n" for x in rows));return p
 def test_ingest_license_quota_secret_and_drop_log(self):
  rows=[{"source_id":"s","source_url":"https://example.org","revision":"abc","license":"MIT","attribution":"author","text":"safe sample","rights_evidence_url":"https://example.org/license","rights_review":{"status":"approved","review_reference":"review-1","reviewed_at":"2026-12-30"},"safety":{"secrets_scrubbed":True,"pii_reviewed":True}},
        {"source_id":"s","source_url":"https://example.org","revision":"abc","license":"UNKNOWN","attribution":"author","text":"bad license","rights_evidence_url":"https://example.org/license","rights_review":{"status":"approved","review_reference":"review-1","reviewed_at":"2026-12-30"},"safety":{"secrets_scrubbed":True,"pii_reviewed":True}},
        {"source_id":"s","source_url":"https://example.org","revision":"abc","license":"MIT","attribution":"author","text":"ghp_abcdefghijklmnopqrstuvwxyz123456","rights_evidence_url":"https://example.org/license","rights_review":{"status":"approved","review_reference":"review-1","reviewed_at":"2026-12-30"},"safety":{"secrets_scrubbed":True,"pii_reviewed":True}}]
  p=self.write("in.jsonl",rows);accepted,report=ingest({"s":p},{"s":1},{"MIT"},self.root/"report.json")
  self.assertEqual(len(accepted),1);self.assertEqual(report["drop_reasons"]["license_not_allowlisted"],1);self.assertEqual(report["drop_reasons"]["secret_or_credential"],1)
 def test_contamination_detects_exact_and_ngram(self):
  a=self.write("train.jsonl",[{"text":"alpha beta gamma delta epsilon zeta eta theta iota kappa"}])
  b=self.write("eval.jsonl",[{"id":"leak","text":"new alpha beta gamma delta epsilon zeta eta theta iota kappa tail"}])
  report=check(a,b,threshold=.99,ngram=5);self.assertFalse(report["passed"]);self.assertEqual(report["contaminated"],1)
 def test_curriculum_proportions_and_replay(self):
  paths={}
  for stage in ("one","two","three"):paths[stage]=self.write(stage+".jsonl",[{"text":stage,"source":"unit","license":"CC0"}])
  replay=self.write("replay.jsonl",[{"text":"replay-"+str(i),"source":"unit","license":"CC0"} for i in range(10)])
  report=mix({"stage1":paths["one"],"stage2":paths["two"],"stage3":paths["three"]},replay,self.root/"mix.jsonl",100,7,.10)
  self.assertEqual(report["stage_quotas"],{"stage1":25,"stage2":35,"stage3":40});self.assertEqual(report["replay_records"],10)
 def test_sandbox_refuses_stub_and_unsafe_path(self):
  with self.assertRaises(ValueError):run({"../escape.py":"print(1)"})
  with self.assertRaises(ValueError):run({"test_x.py":"def test_x(): pass"})
if __name__=="__main__":unittest.main()
