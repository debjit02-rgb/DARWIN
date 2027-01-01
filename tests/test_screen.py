import json
from pathlib import Path
import unittest
from backend.challenger import manifest
from backend.engine import optimize
from backend.suite import Example


class ScreenTests(unittest.TestCase):
    cases = [Example("a","a","plain","x"), Example("b","b","protected","x",True),
             Example("c","c","Callable type: bound method\nSignature: f(this, x)","x"),
             Example("d","d","reserved","x",reserved=True)]

    def test_rejection_skips_only_development_calls(self):
        def chat(system, question, stage):
            if stage == "proposal":
                self.assertNotIn("reserved",question)
                return '{"guidance":"check order"}'
            return "bad" if question.startswith("Callable") else "x"
        full = optimize(self.cases,chat,rounds=1)
        fast = optimize(self.cases,chat,rounds=1,screen=True)
        self.assertEqual(full["selected"],fast["selected"])
        self.assertEqual(full["reserved"],fast["reserved"])
        self.assertEqual(fast["screening"]["skipped"],2)
        self.assertEqual(full["calls"]-fast["calls"],2)
        self.assertEqual(len(fast["candidates"]),1)

    def test_survivor_keeps_order_and_budget(self):
        policies = iter(["first","second"])
        def chat(system, question, stage):
            if stage=="proposal":
                return json.dumps({"guidance":next(policies)})
            if system.startswith("first") and question.startswith("Callable"):
                return "bad"
            return "x" if system.startswith("second") or question=="protected" else "bad"
        r=optimize(self.cases,chat,rounds=2,budget=11,screen=True)
        self.assertEqual(r["calls"],11)
        self.assertEqual(r["selected"],1)
        self.assertEqual([e["key"] for e in r["candidates"][1]["evidence"]],["a","b","c"])

    def test_manifest(self):
        self.assertEqual(manifest(),json.loads(Path("docs/evaluation/policy-v3.json").read_text()))
