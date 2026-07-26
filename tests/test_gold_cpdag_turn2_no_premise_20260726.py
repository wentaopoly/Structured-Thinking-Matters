import importlib.util, json, tempfile, unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("runner",ROOT/"scripts/ray_gold_cpdag_turn2_no_premise_20260726.py")
runner=importlib.util.module_from_spec(spec); assert spec.loader; spec.loader.exec_module(runner)
vspec=importlib.util.spec_from_file_location("validator",ROOT/"analysis/validate_gold_cpdag_turn2_no_premise_20260726.py")
validator=importlib.util.module_from_spec(vspec); assert vspec.loader; vspec.loader.exec_module(validator)

class NoPremiseTurn2Tests(unittest.TestCase):
 def setUp(self):
  self.base=ROOT/"experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42"
  self.data=ROOT/"datasets/corr2cause/test.csv";self.oracle=ROOT/"analysis/oracle_cpdag_id.json"
 def pf(self,sr=None,sp=None):
  sr=sr or self.base/"results.json";sp=sp or self.base/"frozen_plan.json"
  return runner.preflight(sr,sp,self.data,self.oracle,expected_source_sha256=runner.sha256(sr),expected_plan_sha256=runner.sha256(sp),model_path="p",model_revision="r",decoder={})
 def test_seed42_preflight_uses_selected_not_raw(self):
  m,msgs,_=self.pf()
  self.assertEqual((m["n"],m["predicted_graph_prompt_available"],m["arm_prompt_counts"]["total_first_round"]),(128,117,245))
  self.assertNotIn("Premise:",msgs[0][1][1]["content"])
  self.assertEqual(msgs[0][1][1]["content"], 'Can we deduce the following: A directly causes B.? Answer "Yes" or "No".\n')
 def test_raw_present_selected_null_is_missing(self):
  with tempfile.TemporaryDirectory() as d:
   d=Path(d); source=json.loads((self.base/"results.json").read_text());source["records"][0]["predicted_graph"]=None
   (d/"results.json").write_text(json.dumps(source)); (d/"plan.json").write_text((self.base/"frozen_plan.json").read_text())
   m,_,_=self.pf(d/"results.json",d/"plan.json")
   self.assertFalse(m["selected"][0]["predicted_available"]); self.assertEqual(m["predicted_graph_prompt_available"],116)
 def test_validator_fails_closed_on_manifest_tamper(self):
  with tempfile.TemporaryDirectory() as d:
   d=Path(d);m,_,_=self.pf();runner.write(d/"frozen_manifest.json",m)
   self.assertFalse(validator.validate(d,self.data,self.oracle)["outcome_evidence"])
   m["ordered_ids"][0]=999;runner.write(d/"frozen_manifest.json",m)
   self.assertFalse(validator.validate(d,self.data,self.oracle)["outcome_evidence"])
if __name__=="__main__": unittest.main()
