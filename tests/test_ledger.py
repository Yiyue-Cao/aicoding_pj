import unittest
from ticktrace.ledger import assess
from tools.fixtures import sample, event, book

TAGS = dict(zip("DBAEXCT","intent quote arrival entry exit fee touch".split()))


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.cases = sample()["cases"]
        self.c = self.cases[0]
        self.events = self.c["events"]

    def test_six_ticks(self):
        r = assess(self.c, TAGS)
        self.assertEqual([x["value"] for x in r["rows"]], ["4","-3","-1","-1","-1"])
        self.assertEqual(r["net"], "-2")

    def test_no_lookahead(self):
        r = assess(self.cases[1], TAGS)
        self.assertEqual((r["net"], r["rows"][1]["key"], r["rows"][1]["value"]), ("-2","combined","-4"))

    def test_close_touch_partial_and_fee(self):
        for c in (self.cases[2],self.cases[4],self.cases[5]):
            r = assess(c, TAGS)
            self.assertEqual((r["status"], r["net"]), ("PENDING", None))
        self.assertEqual(assess(self.cases[4], TAGS)["unmatched"], 1)

    def test_short_scale_out(self):
        self.assertEqual(assess(self.cases[3], TAGS)["net"], "4.5")

    def test_duplicates(self):
        self.assertEqual(assess(self.cases[6], TAGS)["net"], "4")
        self.assertEqual(assess(self.cases[7], TAGS)["status"], "HOLD")

    def test_half_tick(self):
        self.events[1]["bid"] = 100
        self.assertEqual(assess(self.c, TAGS)["rows"][0]["value"], "3.5")

    def test_bad_fees(self):
        for fee in ("NaN", "-1", 0, "0.00001"):
            self.events[-1]["cost"] = fee
            self.assertIsNone(assess(self.c, TAGS)["net"])

    def test_untrusted_clock(self):
        self.c["clock"] = "local"
        self.assertEqual(assess(self.c, TAGS)["status"],"HOLD")

    def test_inverted_or_duplicate_book(self):
        self.events.append(book("Q9", 0, 110))
        self.assertIsNone(assess(self.c, TAGS)["net"])
        self.events.pop()
        self.events[1]["bid"] = 120
        self.assertIsNone(assess(self.c, TAGS)["net"])

    def test_exit_before_entry(self):
        self.events[-2]["ms"] = 1
        self.assertIsNone(assess(self.c, TAGS)["net"])

    def test_cash_only(self):
        self.events.pop(1)
        r = assess(self.c, TAGS)
        self.assertEqual((r["net"],r["rows"]),("-2",[]))

    def test_distributed_packets(self):
        from tools.fixtures import ROOT
        import json
        for name in ["session","alternate","late"]:
            data = json.loads((ROOT/"examples"/(name+".json")).read_text(encoding="utf8"))
            self.assertTrue(data["cases"])
            if name=="session":
                self.assertEqual(data, sample())
