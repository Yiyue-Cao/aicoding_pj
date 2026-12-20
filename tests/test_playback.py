import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
from ticktrace.workflow import execute, read, ROOT
from tools.assemble import replay_and_check


class ReplayTests(unittest.TestCase):
    def setUp(self):
        d=TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.out=Path(d.name)
        self.packet=read(ROOT/"examples/session.json")

    def test_recording_is_offline_and_complete(self):
        calls=[]
        with patch("ticktrace.board.infer",side_effect=AssertionError("unexpected network")):
            r=execute(self.packet,self.out,"replay",progress=calls.append)
        replay_and_check(r,read(ROOT/"reports/review.json"))
        self.assertEqual([x["role"] for x in calls if x["stage"]=="dispatch"],
                         ["mapper","signal","analyst","critic","analyst","critic","editor"])

    def test_resume_mid_challenge(self):
        self.assertIsNone(execute(self.packet,self.out,"replay",pause="challenge"))
        calls=[]
        r=execute(self.packet,self.out,"replay",True,progress=calls.append)
        replay_and_check(r,read(ROOT/"reports/review.json"))
        self.assertEqual(next(c for c in calls if c["stage"]=="dispatch")["ids"],["TR-02","TR-03"])

    def test_new_packet_cannot_reuse_tape(self):
        self.packet["cases"][0]["question"]="Different question"
        with self.assertRaisesRegex(ValueError,"archived packet"):
            execute(self.packet,self.out,"replay")

    def test_rejected_early_pilot(self):
        import json
        pilot=[json.loads(row) for row in (ROOT/"evidence/mapper-pilot.jsonl").read_text(encoding="utf8").splitlines()]
        self.assertEqual(pilot[1]["checks"]["A"]["mapped"],"unknown")
        self.assertEqual(set(pilot[2]["computed"].values()),{"HOLD"})
        result=execute(self.packet,self.out,"replay")
        first=result["cases"][0]["steps"][0]["checks"]
        self.assertEqual(first["A"]["tool"],"timestamp")
        self.assertEqual(first["C"]["tool"],"cost")
        self.assertEqual(result["closed"],4)
