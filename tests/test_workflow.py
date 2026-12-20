import csv
import json
from decimal import Decimal
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
from unittest.mock import patch

from ticktrace.render import render
from ticktrace.workflow import ROOT, read, execute, publish, sign, digest
from tools.fixtures import sample


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.packet = sample()

    def product(self, **options):
        r = execute(self.packet, self.dir, **options)
        if r is not None:
            publish(self.dir,r,*render(r))
        return r

    def test_resume_after_pause(self):
        self.assertIsNone(self.product(pause="draft"))
        with patch("ticktrace.workflow.assess",side_effect=AssertionError("unnecessary work")):
            r = self.product(resume=True)
        self.assertEqual((r["closed"],r["net"]),(4,"4.5"))
        self.assertEqual(r["priority"]["cases"],["TR-08"])

    def test_late_and_replayed_receipt(self):
        base = self.product()
        self.packet = read(ROOT/"examples/late.json")
        update = self.product(resume=True)
        self.assertEqual((update["closed"],update["net"]),(5,"2.5"))
        self.assertEqual(update["cases"][2]["fact"]["duplicates"],["F2"])
        log = read(self.dir/"state.json")["state"]["trace"]
        self.assertEqual(next(x for x in log if x["stage"]=="resume")["changed"],["TR-03"])
        self.assertTrue((self.dir/"versions"/digest(base)/"memo.md").is_file())
        self.assertEqual(update,self.product(resume=True))

    def test_no_double_count_in_ledger(self):
        r = self.product()
        with (self.dir/"ledger.csv").open(encoding="utf8") as f:
            total = sum(Decimal(row["net_tick_lots"] or "0") for row in csv.DictReader(f))
        self.assertEqual(total,Decimal(r["net"]))

    def test_corrupt_state(self):
        self.product(pause="ledger")
        p = self.dir/"state.json"
        data = read(p)
        data["state"]["revision"]=999
        p.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,"Corrupt"):
            self.product(resume=True)

    def test_never_overwrite(self):
        self.product()
        with self.assertRaisesRegex(ValueError,"Existing"):
            self.product()

    def test_reject_cross_session_and_deletion(self):
        self.product()
        self.packet["session"]="OTHER"
        with self.assertRaisesRegex(ValueError,"changed"):
            self.product(resume=True)
        self.packet = sample()
        self.packet["cases"].pop()
        with self.assertRaisesRegex(ValueError,"disappeared"):
            self.product(resume=True)

    def test_review_bound_to_version(self):
        a = self.product()
        sign(self.dir,"Test reviewer",digest(a))
        self.packet = read(ROOT/"examples/late.json")
        b = self.product(resume=True)
        self.assertFalse((self.dir/"versions"/digest(b)/"owner.json").exists())
        with self.assertRaisesRegex(ValueError,"exact completed"):
            sign(self.dir,"Test reviewer",digest(a))
        (self.dir/"memo.md").write_text("edited report")
        with self.assertRaisesRegex(ValueError,"Artifact changed"):
            sign(self.dir,"Test reviewer",digest(b))

    def test_only_unknown_input(self):
        self.packet["labels"]["C"]="ambiguous field"
        self.packet["cases"]=self.packet["cases"][:1]
        r=self.product()
        self.assertEqual((r["net"],r["closed"]),(None,0))
        self.assertEqual(r["cases"][0]["fact"]["status"],"HOLD")

    def test_slot_uniqueness(self):
        self.packet["cases"].append(self.packet["cases"][0])
        with self.assertRaisesRegex(ValueError,"Duplicate case"):
            self.product()

    def test_script_is_escaped(self):
        self.packet["cases"][0]["question"]="</script><script>alert(1)</script>"
        self.product()
        self.assertNotIn("<script>alert",(self.dir/"index.html").read_text(encoding="utf8"))

    def test_timing_and_selection(self):
        r = self.product()
        full, limited, pending, short = r["cases"][:4]
        self.assertEqual(full["fact"]["signal"]["choice"],"arrival")
        self.assertEqual(limited["fact"]["signal"]["choice"],"fade")
        self.assertIsNone(pending["fact"]["net"])
        self.assertEqual(pending["fact"]["signal"]["curve"][-1]["value"],"4")
        self.assertEqual(short["fact"]["signal"]["curve"][-1]["value"],"7")

    def test_bad_model_path_cannot_create_data(self):
        from ticktrace.investigate import signals
        from ticktrace.board import Board, pick
        from ticktrace.ledger import assess
        from ticktrace.agents import map_labels
        c = self.packet["cases"][1]
        fact = assess(c,map_labels(self.packet["labels"],"local")[0])
        with patch("ticktrace.board.infer",return_value={c["id"]:pick("arrival","coverage","Test response.")}):
            signals(Board("codex",{},lambda *a,**kw:None),[c],{c["id"]:fact})
        self.assertTrue(fact["signal"]["fallback"])
        self.assertNotEqual(fact["signal"]["choice"],"arrival")
