from dataclasses import asdict
import json
import unittest

from backend.bundle import blockers
from backend.engine import decode, InvalidProposal, optimize, RECEIVER_RULE
from backend.suite import Example


class BindingGateTests(unittest.TestCase):
    def test_binding_rule_owned_by_engine(self):
        for guidance in ("For bound methods include the receiver parameter", "Keep self", "Drop cls"):
            with self.assertRaises(InvalidProposal):
                decode(json.dumps(dict(guidance=guidance)))
        policy = decode('{"guidance":"Check all defaults"}')
        self.assertEqual(policy.instructions().count(RECEIVER_RULE), 1)
        self.assertEqual(decode(json.dumps(asdict(policy))), policy)

    def run_case(self, reserved):
        cases = [Example("simple","train","simple","x"),
                 Example("other","test","other","y",reserved=True),
                 Example("bound","extra","Callable type: bound method\nSignature: f(owner, x)",
                         "x",reserved=reserved)]
        def chat(system, question, stage):
            if stage == "proposal":
                return '{"guidance":"Check defaults"}'
            if question.startswith("Callable"):
                return "owner, x"
            return "x" if question=="simple" and "Check defaults" in system else "y"
        return optimize(cases, chat, rounds=1)

    def test_shared_development_error_prevents_selection(self):
        r = self.run_case(False)
        self.assertEqual(r["selected"], 0)
        self.assertEqual(r["candidates"][1]["bound_failures"], ["bound"])

    def test_reserved_failure_blocks_export_without_changing_selection(self):
        r = self.run_case(True)
        self.assertEqual(r["selected"], 1)
        self.assertEqual(r["reserved"]["losses"], [])
        self.assertIn("Unresolved bound-method cases", blockers(r))
