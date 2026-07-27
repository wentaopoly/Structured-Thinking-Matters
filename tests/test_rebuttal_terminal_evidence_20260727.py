import concurrent.futures
import datetime as dt
import importlib.util
import io
import tarfile
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).parents[1] / "scripts" / "rebuttal_terminal_evidence_20260727.py"
SPEC = importlib.util.spec_from_file_location("terminal_evidence", MODULE)
e = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(e)

H = "a" * 64

def mapping(port=8265):
    return {"schema_version": e.CONTROL_MAPPING_SCHEMA_VERSION, "logical_cluster": "c",
            "kubeconfig_sha256": H, "k8s_context": "ctx", "k8s_namespace": "ns",
            "head_target": {"kind":"Pod", "name":"head", "uid":"u"},
            "ray": {"version":"2", "git_commit":"g", "session_start_ms": 2000000000000},
            "remote_dashboard_port": 8265, "local_dashboard_port": port,
            "port_forward_pid": 12, "process_start_identity":"p:1", "socket_identity":"s:1",
            "invocation_sha256": "b"*64, "observed_utc":"2026-07-27T10:00:00.000000Z"}

def raw(end=1780000000000, tag="x", submission="job"):
    return {"status":"SUCCEEDED", "driver_exit_code":0, "start_time":1779999999000,
            "end_time":end, "submission_id":submission,
            "metadata":{"tag":tag, "unselected":"permitted"}, "unknown": {"okay": True}}

def tar_bytes(entries, *, mode="w"):
    data=io.BytesIO()
    with tarfile.open(fileobj=data, mode=mode) as t:
        for name, content, kind in entries:
            info=tarfile.TarInfo(name); info.size=len(content)
            if kind == "symlink": info.type=tarfile.SYMTYPE; info.linkname="x"; t.addfile(info)
            elif kind == "directory": info.type=tarfile.DIRTYPE; info.size=0; t.addfile(info)
            else: t.addfile(info, io.BytesIO(content))
    return data.getvalue()

class EvidenceTests(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.m=mapping()
    def tearDown(self): self.tmp.cleanup()
    def obs(self, *args): return self.m
    def get(self, endpoint): return 200, {"Content-Type":"application/json; charset=utf-8"}, e.canonical_json_bytes(raw())
    def cap(self, **kw):
        return e.capture_terminal(self.root, self.m, "job", "http://127.0.0.1:8265/api/jobs/job",
          {"http://127.0.0.1:8265/api/jobs/job"}, {"tag":"x"}, self.obs, self.get,
          now=dt.datetime(2026,7,27,10,tzinfo=dt.timezone.utc), **kw)
    def source(self): return {"kind":"kubectl","pod_uid":"u","immutable_path":"/x","command_identity":"kubectl-v1"}
    def validator(self, submission, terminal, source, manifest): return submission=="job" and source==self.source()

    def test_strict_duplicate_nonfinite_and_nonobject(self):
        for b in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":Infinity}'):
            with self.assertRaises(e.EvidenceError): e.strict_json_loads(b)
        with self.assertRaises(e.EvidenceError): e.strict_json_loads(b"[]", require_object=True)

    def test_mapping_unknown_bool_and_port_mutation(self):
        for mutate in (lambda x:x.update(extra=1), lambda x:x.update(local_dashboard_port=True),
                       lambda x:x.update(local_dashboard_port=70000)):
            x=mapping(); mutate(x)
            with self.assertRaises(e.EvidenceError): e.validate_control_plane_mapping(x)
        self.assertNotEqual(e.canonical_hash(mapping(1)), e.canonical_hash(mapping(2)))

    def test_create_once_equality_conflict_and_pointer(self):
        p=self.root/"x"; self.assertTrue(e.create_if_absent(p,b"a")); self.assertFalse(e.create_if_absent(p,b"a"))
        with self.assertRaises(e.ConflictError): e.create_if_absent(p,b"b")
        self.assertTrue(e.write_pointer_certificate(self.root/"p", H, {"reason":"x"}))
        with self.assertRaises(e.ConflictError): e.write_pointer_certificate(self.root/"p", "b"*64, {"reason":"x"})

    def test_success_capture_retains_raw_bytes_and_reuses_admission(self):
        body=b'{"metadata":{"unselected":"permitted","tag":"x"},"submission_id":"job","end_time":1780000000000,"driver_exit_code":0,"start_time":1779999999000,"status":"SUCCEEDED","unknown":{"okay":true}}'
        get=lambda _: (200, {"Content-Type":"application/json; charset=utf-8"}, body)
        a=e.capture_terminal(self.root,self.m,"job","http://127.0.0.1:8265/api/jobs/job",
          {"http://127.0.0.1:8265/api/jobs/job"},{"tag":"x"},self.obs,get,
          now=dt.datetime(2026,7,27,10,tzinfo=dt.timezone.utc))
        b=e.capture_terminal(self.root,self.m,"job","http://127.0.0.1:8265/api/jobs/job",
          {"http://127.0.0.1:8265/api/jobs/job"},{"tag":"x"},self.obs,get,
          now=dt.datetime(2026,7,27,10,tzinfo=dt.timezone.utc))
        self.assertEqual(a,b)
        self.assertEqual(a["raw_sha256"], e.sha256_hex(body))
        raw_path = self.root / "raw" / (a["raw_sha256"] + ".json")
        self.assertEqual(raw_path.read_bytes(), body)
        self.assertEqual(e.verify_content_addressed_file(raw_path, a["raw_sha256"]), body)
        self.assertEqual(a["projected_terminal"]["start_time_ms"], 1779999999000)
        self.assertEqual(a["projected_terminal"]["end_time_ms"], 1780000000000)

    def test_concurrent_admitters(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            rs=list(pool.map(lambda _: self.cap(), range(4)))
        self.assertTrue(all(x==rs[0] for x in rs))

    def test_first_capture_cannot_be_replaced_even_earlier(self):
        a=self.cap()
        def old(_): return 200,{"content-type":"application/json"},e.canonical_json_bytes(raw(1779999999999))
        with self.assertRaises(e.ConflictError):
            e.capture_terminal(self.root,self.m,"job","http://127.0.0.1:8265/api/jobs/job", {"http://127.0.0.1:8265/api/jobs/job"},{"tag":"x"},self.obs,old,now=dt.datetime(2026,7,27,10,tzinfo=dt.timezone.utc))
        self.assertEqual(e.strict_json_load_path(self.root/"admissions"/(e.sha256_hex(b"job")+".json"))["capture_sha256"],a["capture_sha256"])

    def test_identity_retarget_and_local_remote_port(self):
        calls=[self.m, mapping(9000)]
        def flip(*args): return calls.pop(0)
        with self.assertRaises(e.EvidenceError):
            e.capture_terminal(self.root,self.m,"job","http://127.0.0.1:8265/api/jobs/job", {"http://127.0.0.1:8265/api/jobs/job"},{"tag":"x"},flip,self.get)
        m2=mapping(); m2["remote_dashboard_port"]=9999
        with self.assertRaises(e.EvidenceError): e.capture_terminal(self.root,m2,"job","http://127.0.0.1:8265/api/jobs/job", {"http://127.0.0.1:8265/api/jobs/job"},{"tag":"x"},self.obs,self.get)

    def test_http_malformed_json_and_timestamp_rejections(self):
        for result in ((404,{"content-type":"application/json"},b"{}"),(200,{"content-type":"text/plain"},b"{}"),(200,{"content-type":"application/json"},b'{')):
            with self.assertRaises(e.EvidenceError): e.capture_terminal(self.root,self.m,"job","http://127.0.0.1:8265/api/jobs/job", {"http://127.0.0.1:8265/api/jobs/job"},{"tag":"x"},self.obs,lambda _:result)
        for value in (True, -1, 4000000000001):
            x=raw(); x["start_time"]=value
            with self.assertRaises(e.EvidenceError): e.projected_terminal(x,"job",{"tag":"x"})
        x=raw(1780001000000)
        with self.assertRaises(e.EvidenceError): e.validate_projected_terminal(e.projected_terminal(x,"job",{"tag":"x"}),"2026-05-28T00:00:00.000000Z")

    def test_ray_schema_submission_exit_metadata_and_time_rejections(self):
        for mutate in (
            lambda x: x.update(submission_id="other"),
            lambda x: x.update(driver_exit_code=True),
            lambda x: x.update(driver_exit_code=1),
            lambda x: x.update(metadata={"tag":"wrong"}),
            lambda x: x.pop("metadata"),
            lambda x: x.update(metadata={"tag": True}),
            lambda x: x.update(start_time=1780000000001),
        ):
            x=raw(); mutate(x)
            with self.assertRaises(e.EvidenceError): e.projected_terminal(x,"job",{"tag":"x"})
        x=raw(); x["metadata"]={"tag":1}
        with self.assertRaises(e.EvidenceError): e.projected_terminal(x,"job",{"tag":True})
        projection=e.projected_terminal(raw(),"job",{"tag":"x"})
        self.assertEqual(projection["native_driver_exit"], 0)

    def test_tar_unsafe_truncated_duplicate_and_symlink(self):
        for data in (b"not a tar", tar_bytes([( "../x",b"x","file")]), tar_bytes([( "x",b"x","symlink")]), tar_bytes([( "x",b"a","file"),("x",b"b","file")])):
            with self.assertRaises(e.EvidenceError): e.tar_member_manifest(data)
        manifest, _ = e.tar_member_manifest(tar_bytes([
            ("candidate/", b"", "directory"), ("candidate/x", b"x", "file")
        ]))
        self.assertEqual([item["path"] for item in manifest], ["candidate/x"])

    def test_tar_admission_conflicts_and_reuse(self):
        terminal=self.cap(); tar=tar_bytes([("result.json",b"{}","file")]); mh=e.canonical_hash(self.m)
        a=e.admit_tar(self.root,mh,"job",terminal["capture_sha256"],self.source(),tar,self.validator)
        b=e.admit_tar(self.root,mh,"job",terminal["capture_sha256"],self.source(),tar,self.validator); self.assertEqual(a,b)
        repacked=tar_bytes([("result.json",b"{}","file"),("z",b"","file")])
        with self.assertRaises(e.ConflictError): e.admit_tar(self.root,mh,"job",terminal["capture_sha256"],self.source(),repacked,self.validator)
        with self.assertRaises(e.EvidenceError): e.admit_tar(self.root,mh,"other",terminal["capture_sha256"],self.source(),tar,self.validator)

    def test_tar_cross_source_and_validator_failure(self):
        terminal=self.cap(); tar=tar_bytes([("x",b"1","file")]); mh=e.canonical_hash(self.m)
        e.admit_tar(self.root,mh,"job",terminal["capture_sha256"],self.source(),tar,self.validator)
        s={"kind":"s3","prefix":"p","object":"o","final_receipt_sha256":H,"artifact_manifest_sha256":"b"*64}
        with self.assertRaises(e.ConflictError): e.admit_tar(self.root,mh,"job",terminal["capture_sha256"],s,tar,lambda *x:True)

if __name__ == "__main__": unittest.main()
