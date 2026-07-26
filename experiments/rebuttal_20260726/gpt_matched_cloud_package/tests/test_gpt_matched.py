import json, sys, unittest
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from gpt_matched_common import MANIFEST_REGISTRY, MODELS, safe_base_url
from gpt_matched_frozen_protocol import ANALYSIS_FIELDS, exact_analysis
from gpt_matched_manifest import rows
from gpt_matched_runner import Caller, execute_arm, final_answer, registry_examples
from gpt_matched_validate import classification, exact_mcnemar
from gpt_matched_validate import arm_events_valid
from gpt_toolchoice_probe import probe_order
DATASET=ROOT/"data"/"corr2cause_test.csv"
class R:
    def __init__(self,text="",calls=()): self.id="r"; self.model="snapshot"; self.output_text=text; self.output=list(calls)
    def model_dump(self): return {"id":self.id,"model":self.model,"output_text":self.output_text,"output":[x.model_dump() for x in self.output]}
class Call:
    type="function_call"; name="CausalAnalysis"; call_id="c1"
    def __init__(self,args): self.arguments=args
    def model_dump(self): return {"type":self.type,"name":self.name,"call_id":self.call_id,"arguments":self.arguments}
class FakeResponses:
    def __init__(self,rs): self.rs=list(rs); self.calls=[]
    def create(self,**kw): self.calls.append(kw); return self.rs.pop(0)
class Fake:
    def __init__(self,rs): self.responses=FakeResponses(rs)
class Tests(unittest.TestCase):
 def test_manifest_registry_and_fifty(self):
    smoke=ROOT/"manifests/corr2cause_smoke.jsonl"; got,h=registry_examples(smoke)
    self.assertEqual(len(got),50); self.assertIn(h,MANIFEST_REGISTRY)
 def test_schema_and_answer(self):
    args={f:(["A"] if f=="variables" else []) for f in ANALYSIS_FIELDS}; self.assertEqual(exact_analysis(json.dumps(args)),args)
    args["reasoning_summary"]=[]
    with self.assertRaises(ValueError): exact_analysis(json.dumps(args))
    self.assertEqual(final_answer("x\nAnswer: Yes"),1)
    with self.assertRaises(ValueError): final_answer("maybe")
 def test_crash_resume_reuses_saved_turn_one(self):
    ex=rows(DATASET,"smoke")[0]; saved={"id":"r1","model":"snapshot","output_text":"prior reasoning","output":[]}
    state={"example":ex,"arms":{"baseline":{"status":"running","turns":{"1":{"response":saved,"request":{} }},"events":[]}}}; saves=[]
    fake=Fake([R("final\nAnswer: No")]); c=Caller("https://x","secret","gpt-5.6-terra","snap",state,"baseline",lambda:saves.append(1),client=fake)
    execute_arm(c,"baseline",ex)
    self.assertEqual(len(fake.responses.calls),1); self.assertEqual(state["arms"]["baseline"]["prediction"],0)
 def test_orphaned_request_started_is_durably_classified(self):
    state={"arms":{"baseline":{"status":"running","turns":{},"events":[{"event":"request_started","turn":1,"attempt":1,"api":"responses","endpoint":"https://x","endpoint_snapshot":"snap","request":{}}]}}}
    fake=Fake([R("reasoning")]); saves=[]
    c=Caller("https://x","secret","gpt-5.6-terra","snap",state,"baseline",lambda:saves.append(1),client=fake)
    c.call(1,[{"role":"user","content":"x"}])
    events=state["arms"]["baseline"]["events"]
    self.assertEqual(events[0]["event"],"request_interrupted_unknown_outcome")
    self.assertEqual(events[1]["attempt"],2)
    self.assertEqual(events[1]["event"],"response")
    self.assertTrue(saves)
 def test_forced_tool_and_materialization(self):
    ex=rows(DATASET,"smoke")[0]; args=json.dumps({"variables":["A"],"skeleton":[],"non_adjacent":[],"v_structures":[],"directed":[],"undirected":[]})
    state={"example":ex,"arms":{}}; fake=Fake([R(calls=[Call(args)]),R("Answer: Yes")]); c=Caller("https://x","secret","gpt-5.6-terra","snap",state,"structured",lambda:None,client=fake)
    execute_arm(c,"structured",ex); req=fake.responses.calls[0]
    self.assertEqual(req["tool_choice"],{"type":"function","name":"CausalAnalysis"}); self.assertEqual(state["arms"]["structured"]["prediction"],1)
    run={"model":"gpt-5.6-terra","endpoint":"https://x","endpoint_snapshot":"snap"}
    self.assertTrue(arm_events_valid(state["arms"]["structured"],"structured",run))
    state["arms"]["structured"]["materialized_analysis"]="tampered"
    self.assertFalse(arm_events_valid(state["arms"]["structured"],"structured",run))
 def test_url_and_metrics(self):
    self.assertEqual(safe_base_url("https://example/v1/"),"https://example/v1")
    with self.assertRaises(ValueError): safe_base_url("https://key@example/v1")
    self.assertEqual(classification([0,1],[0,1])["accuracy"],1); self.assertEqual(exact_mcnemar(0,0),1)
 def test_probe_order_is_counterbalanced(self):
    smoke=registry_examples(ROOT/"manifests/corr2cause_smoke.jsonl")[0]
    orders=[probe_order(x) for x in smoke]
    self.assertEqual(orders.count("auto_forced"),25)
    self.assertEqual(orders.count("forced_auto"),25)
if __name__=="__main__": unittest.main()
