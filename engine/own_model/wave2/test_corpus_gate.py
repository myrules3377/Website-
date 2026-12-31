import hashlib,json,tempfile,unittest
from pathlib import Path
from .corpus_gate import verify
class CorpusGateTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.q=self.root/"q.json"
  self.q.write_text(json.dumps({"source_quotas":{"1":1,"2":1}}))
 def tearDown(self): self.tmp.cleanup()
 def row(self,s,t):
  return {"source_id":str(s),"source_url":"https://example.org/source","revision":"abc","license":"MIT","attribution":"Authors","text":t,"content_sha256":hashlib.sha256(t.encode()).hexdigest(),"rights_evidence_url":"https://example.org/license","rights_review":{"status":"approved","review_reference":"human-review-1","reviewed_at":"2026-12-30"},"safety":{"secrets_scrubbed":True,"pii_reviewed":True}}
 def write(self,n,rows): (self.root/f"{n}.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows))
 def test_valid_fixture(self):
  self.write("train",[self.row(1,"a"),self.row(2,"b")]);self.write("validation",[self.row(1,"c")]);self.write("test",[self.row(2,"d")])
  self.assertTrue(verify(self.root,self.q,2)["passed"])
 def test_hash_and_rights_review_fail_closed(self):
  a=self.row(1,"a");a["content_sha256"]="0"*64;b=self.row(2,"b");b["rights_review"]={"status":"pending"}
  self.write("train",[a,b]);self.write("validation",[self.row(1,"c")]);self.write("test",[self.row(2,"d")])
  r=verify(self.root,self.q,2);self.assertFalse(r["passed"]);self.assertTrue(any("content_sha256 mismatch" in x for x in r["errors"]));self.assertTrue(any("rights approval" in x for x in r["errors"]))
 def test_exact_eval_leak(self):
  self.write("train",[self.row(1,"same"),self.row(2,"b")]);self.write("validation",[self.row(1,"same")]);self.write("test",[self.row(2,"d")])
  r=verify(self.root,self.q,2);self.assertFalse(r["passed"]);self.assertEqual(r["exact_train_eval_overlap"],1)
if __name__=="__main__":unittest.main()
