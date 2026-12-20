import unittest
from copy import deepcopy
from unittest.mock import patch
from ticktrace.agents import validate, draft, map_labels
from ticktrace.critic import review, challenge
from ticktrace.ledger import assess
from tools.fixtures import sample
from tools.evaluate import evaluate


class RoleTests(unittest.TestCase):
    def setUp(self):
        data = sample()
        self.tags = map_labels(data["labels"],"local")[0]
        self.case = data["cases"][0]
        self.fact = assess(self.case,self.tags)
        self.note = draft(self.fact,"timing")

    def test_role_contract(self):
        for ans in ([],[dict(id="abc",choice="oops")],[dict(id="abc",choice="ok")]*2):
            with self.assertRaises(ValueError):
                validate({"abc":"input"},["ok"],ans)

    def test_peer_vetoes_bad_cash(self):
        self.fact["net"]="8"
        self.assertEqual(challenge(self.case,self.tags,self.fact,draft(self.fact,"general"))[0],"hold")

    def test_repair_unsupported_language(self):
        self.note["text"]="A faster gateway guarantees a profit."
        results = review([self.case],self.tags,{"TR-01":self.fact},{"TR-01":self.note},"local")
        self.assertEqual([r["verdict"] for r in results["TR-01"]],["revise","accept"])

    def test_retry_limit(self):
        with patch("ticktrace.critic.infer",return_value={"TR-01":"revise"}):
            results = review([self.case],self.tags,{"TR-01":self.fact},{"TR-01":self.note},"codex")
        self.assertEqual([r["verdict"] for r in results["TR-01"]],["revise","revise","hold"])

    def test_backwards_compatibility(self):
        self.assertEqual(evaluate()["candidate"]["correct"],9)
