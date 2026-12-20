import unittest
from copy import deepcopy
from unittest.mock import patch
from ticktrace.agents import validate, draft, map_labels
from ticktrace.critic import challenge
from ticktrace.board import Board, pick
from ticktrace.workflow import execute
from tempfile import TemporaryDirectory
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
        self.assertEqual(challenge(self.case,self.tags,self.fact,self.note)[0],"revise")

    def test_retry_limit(self):
        original=Board.ask
        def dispute(self,role,jobs,tools,local):
            if role=="critic":
                local={i:pick("revise","clear","Test a repeated veto.") for i in jobs}
            return original(self,role,jobs,tools,local)
        with patch.object(Board,"ask",dispute), TemporaryDirectory() as temp:
            r=execute(sample(),temp)
        self.assertEqual([v["verdict"] for v in r["cases"][0]["review"]],["revise","revise","hold"])
        self.assertIsNone(r["net"])

    def test_backwards_compatibility(self):
        self.assertEqual(evaluate()["candidate"]["correct"],9)
