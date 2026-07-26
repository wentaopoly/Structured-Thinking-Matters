import concurrent.futures, json, sys, tempfile, threading, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from gpt_matched_common import MANIFEST_REGISTRY, MODELS, safe_base_url
from gpt_matched_frozen_protocol import ANALYSIS_FIELDS, exact_analysis
from gpt_matched_manifest import rows
from gpt_matched_runner import Caller, execute_arm, final_answer, persisted_response, registry_examples, validate_max_pairs_in_flight as runner_max_pairs
from gpt_matched_validate import classification, exact_mcnemar
from gpt_matched_validate import arm_events_valid
from gpt_toolchoice_probe import probe_order, run_example as probe_run_example, validate_max_pairs_in_flight as probe_max_pairs
DATASET=ROOT/"data"/"corr2cause_test.csv"
class R:
    def __init__(self,text="",calls=()): self.id="r"; self.model="snapshot"; self.output_text=text; self.output=list(calls)
    def model_dump(self): return {"id":self.id,"model":self.model,"output_text":self.output_text,"output":[x.model_dump() for x in self.output]}
class PropertyTextR:
    def __init__(self,text): self.id="property-r"; self.model="snapshot"; self._text=text; self.output=[]
    @property
    def output_text(self): return self._text
    def model_dump(self): return {"id":self.id,"model":self.model,"output":[]}
class Call:
    type="function_call"; name="CausalAnalysis"; call_id="c1"
    def __init__(self,args): self.arguments=args
    def model_dump(self): return {"type":self.type,"name":self.name,"call_id":self.call_id,"arguments":self.arguments}
class FakeResponses:
    def __init__(self,rs): self.rs=list(rs); self.calls=[]
    def create(self,**kw): self.calls.append(kw); return self.rs.pop(0)
class Fake:
    def __init__(self,rs): self.responses=FakeResponses(rs)
class ProbeClient:
    instances=[]
    barrier=None
    thread_ids=set()
    def __init__(self,**kwargs):
        self.responses=ProbeResponses(self)
        self.instances.append(self)
class ProbeResponses(FakeResponses):
    def __init__(self,client): super().__init__([R(),R()]); self.client=client
    def create(self,**kw):
        if not self.calls and self.client.barrier:
            self.client.thread_ids.add(threading.get_ident())
            self.client.barrier.wait(timeout=2)
        return super().create(**kw)
class RawResponse:
    def __init__(self,raw,text): self.raw=raw; self.output_text=text
    def model_dump(self): return self.raw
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
 def test_final_answer_requires_documented_terminal_marker(self):
    self.assertEqual(final_answer("Reason. Answer: No"),0)
    self.assertEqual(final_answer("Reason. Answer: Yes"),1)
    self.assertEqual(final_answer("Earlier Answer: Yes; revised. Answer: No"),0)
    self.assertEqual(final_answer("reason. aNsWeR: yEs"),1)
    self.assertEqual(final_answer("Reasoning\n\n**Answer: Yes**"),1)
    self.assertEqual(final_answer("reasoning\n\n**aNsWeR: nO**"),0)
    for text,expected in (("Yes",1),("No",0),("Yes!",1),("No.",0),("Reason\nYes",1),("Reason\nNo.",0)):
        self.assertEqual(final_answer(text),expected)
    for text in ("Answer: No.","Answer: Yes!","Reason. No","Answer: Yes then","NotAnswer: Yes","**Answer: Yes","Answer: Yes**","**Answer: Yes**.","**Answer: Yes** then","Not**Answer: Yes**"):
        with self.assertRaises(ValueError,msg=text): final_answer(text)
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
 def test_caller_materializes_sdk_output_text_property(self):
    state={"arms":{}}; saves=[]
    c=Caller("https://x","secret","gpt-5.6-terra","snap",state,"baseline",lambda:saves.append(1),client=Fake([PropertyTextR("final\nAnswer: Yes")]))
    raw=c.call(2,[{"role":"user","content":"x"}])
    self.assertEqual(raw["output_text"],"final\nAnswer: Yes")
    self.assertEqual(state["arms"]["baseline"]["turns"]["2"]["response"]["output_text"],"final\nAnswer: Yes")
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
 def test_max_pairs_in_flight_accepts_one_through_sixty_four(self):
    for validate in (runner_max_pairs,probe_max_pairs):
        self.assertEqual(validate(64),64)
        self.assertEqual(validate("64"),64)
        with self.assertRaises(ValueError): validate(0)
        with self.assertRaises(ValueError): validate(65)
        with self.assertRaises(ValueError): validate(True)
        with self.assertRaises(ValueError): validate("sixteen")
 def test_persisted_response_preserves_unserializable_or_non_text_output(self):
    raw={"id":"no-text"}
    self.assertIs(persisted_response(RawResponse(raw,None)),raw)
    list_raw=["response"]
    self.assertIs(persisted_response(RawResponse(list_raw,"Answer: Yes")),list_raw)
 def test_probe_rejects_resume_provenance_drift_before_client_use(self):
    example=registry_examples(ROOT/"manifests/corr2cause_smoke.jsonl")[0][0]
    with tempfile.TemporaryDirectory() as directory, patch.dict(sys.modules,{"openai":SimpleNamespace(OpenAI=ProbeClient)}):
        path=Path(directory)/(example["example_id"]+".json")
        path.write_text(json.dumps({"example_id":example["example_id"],"order":probe_order(example),"model":"gpt-5.6-terra","endpoint":"https://x","endpoint_snapshot":"snap","max_pairs_in_flight":1,"arms":{}}))
        with self.assertRaisesRegex(RuntimeError,"provenance drift"):
            probe_run_example(example,Path(directory),"https://x","secret","snap","gpt-5.6-terra",2)
 def test_probe_examples_use_independent_clients_and_preserve_pair_order(self):
    smoke=registry_examples(ROOT/"manifests/corr2cause_smoke.jsonl")[0]; examples=[smoke[0],smoke[2]]
    ProbeClient.instances=[]; ProbeClient.barrier=threading.Barrier(2); ProbeClient.thread_ids=set()
    with tempfile.TemporaryDirectory() as directory, patch.dict(sys.modules,{"openai":SimpleNamespace(OpenAI=ProbeClient)}):
        out=Path(directory)
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lambda example:probe_run_example(example,out,"https://x","secret","snap","gpt-5.6-terra",2),examples))
        self.assertEqual(len(ProbeClient.instances),2)
        self.assertEqual(len(ProbeClient.thread_ids),2)
        orders={tuple("forced" if isinstance(call["tool_choice"],dict) else "auto" for call in client.responses.calls) for client in ProbeClient.instances}
        self.assertEqual(orders,{("forced","auto"),("auto","forced")})
        for example in examples:
            state=json.loads((out/(example["example_id"]+".json")).read_text())
            self.assertEqual(set(state["arms"]),set(probe_order(example).split("_")))
if __name__=="__main__": unittest.main()
