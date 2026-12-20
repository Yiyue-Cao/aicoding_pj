import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
from ticktrace.workflow import execute, read, ROOT
from ticktrace.board import Board, pick
from ticktrace.review import probe
from tools.fixtures import sample


class CollaborationTests(unittest.TestCase):
    def setUp(self):
        d=TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.out=Path(d.name)
        self.data=sample()

    def test_real_local_followup(self):
        report=execute(self.data,self.out)
        a,b,c=report["cases"][:3]
        self.assertEqual([s["role"] for s in a["steps"]],["mapper","signal","analyst","critic","editor"])
        self.assertEqual([s["role"] for s in b["steps"]],["mapper","signal","analyst","critic","analyst","critic","editor"])
        self.assertEqual(b["steps"][4]["tool"],"clock_check")
        self.assertIn("+1 ms",b["steps"][4]["result"])
        self.assertEqual(b["steps"][4]["refs"],["A1","Q4"])
        self.assertEqual(c["steps"][4]["tool"],"receipt_check")
        self.assertIn("0 exit receipt",c["steps"][4]["result"])
        self.assertIsNone(c["fact"]["net"])
        self.assertEqual(c["steps"][-1]["choice"],"receipts")

    def test_resume_at_handoff(self):
        self.assertIsNone(execute(self.data,self.out,pause="challenge"))
        calls=[]
        r=execute(self.data,self.out,resume=True,progress=calls.append)
        sent=[(j["role"],j["ids"]) for j in calls if j["stage"]=="dispatch"]
        self.assertEqual([r[0] for r in sent],["analyst","critic","editor"])
        self.assertEqual(sent[0][1],["TR-02","TR-03"])
        self.assertEqual(len(r["cases"][1]["review"]),2)

    def test_new_evidence_changes_the_routing(self):
        r=execute(self.data,self.out)
        u=execute(read(ROOT/"examples/late.json"),self.out,resume=True)
        a,b=(x["cases"][2] for x in (r,u))
        self.assertEqual([len(z["steps"]) for z in (a,b)],[7,5])
        self.assertEqual([a["fact"]["net"],b["fact"]["net"]],[None,"-2"])
        self.assertEqual(b["steps"][-1]["choice"],"reconcile")

    def test_model_can_initiate_an_extra_investigation(self):
        original=Board.ask
        def route(self,role,jobs,tools,local):
            if role=="critic" and "TR-01" in jobs and "identity" in jobs["TR-01"]["tools"]:
                local["TR-01"]=pick("revise","identity","Check repeat IDs before release.")
            return original(self,role,jobs,tools,local)
        with patch.object(Board,"ask",route):
            r=execute(self.data,self.out)
        self.assertEqual(r["cases"][0]["steps"][4]["tool"],"identity")

    def test_cannot_release_without_mandatory_check(self):
        original=Board.ask
        def accept(self,role,jobs,tools,local):
            if role=="critic":
                local={i:pick("accept","clear","No action.") for i in jobs}
            return original(self,role,jobs,tools,local)
        with patch.object(Board,"ask",accept):
            r=execute(self.data,self.out)
        self.assertEqual(r["cases"][1]["review"][0]["source"],"Required policy")
        self.assertEqual(r["cases"][1]["steps"][4]["tool"],"clock_check")

    def test_offline_no_inference(self):
        with patch("ticktrace.board.infer",side_effect=AssertionError("external call")):
            execute(self.data,self.out)
        calls=read(self.out/"calls.json")
        self.assertEqual(len(calls["calls"]),7)

    def test_mismatched_tape_fails_closed(self):
        board=Board("replay",{},lambda *a,**kw:None,[dict(request="altered",role="signal")])
        with self.assertRaisesRegex(ValueError,"Replay mismatch"):
            board.ask("signal",{}, {}, {})

    def test_untrusted_roles_cannot_run_arbitrary_tools(self):
        with patch("ticktrace.board.infer",return_value={"id":pick("accept","erase","Test claim.")}):
            plan=Board("codex",{},lambda *a,**kw:None).ask("critic",{"id":dict(choices=["accept"],tools=["clear"])},{},{"id":{}})
        self.assertEqual(plan["id"]["choice"],"hold")

    def test_live_error_never_becomes_local(self):
        with patch("ticktrace.board.infer",side_effect=RuntimeError("no model")):
            with self.assertRaisesRegex(RuntimeError,"no model"):
                execute(self.data,self.out,"codex")
        self.assertFalse((self.out/"index.html").exists())

    def test_case_order_independent(self):
        self.data["cases"].reverse()
        for i,c in enumerate(self.data["cases"]):
            c["id"]="new-"+str(i)
        report=execute(self.data,self.out)
        self.assertEqual(report["priority"]["cases"],["new-0"])
        self.assertEqual(report["net"],"4.5")
        self.assertEqual(report["cases"][5]["steps"][4]["tool"],"receipt_check")
