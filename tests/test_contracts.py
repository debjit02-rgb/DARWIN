import json
import unittest
from pathlib import Path
from unittest.mock import patch
from django.test import TestCase

from backend.contracts import compare, verify
from backend.engine import optimize
from backend.management.commands.worker import process_one
from backend.memory import mutation_history
from backend.models import Run
from backend.suite import check_suite, signature_suite
from contract_study import splits
from replay_analysis import paired
from tests.test_engine import CASES
from tests.test_api import simulated


class Contracts(unittest.TestCase):
    def test_bound_keyword(self):
        self.assertEqual(verify("Callable type: bound method\nSignature: f(cls,x,/,*args,y,z=0,**kw)", "cls, x"), "x, y")

    def test_no_execution(self):
        self.assertEqual(verify("Callable type: function\nSignature: f(x=untrusted(), *, y=None)", "x"),"(none)")
        with self.assertRaises(ValueError):
            verify("Callable type: function\nSignature: f(): pass\ndef g()", "")

    def test_real_inputs(self):
        cases=splits()
        self.assertEqual([len(x) for x in cases.values()],[18,24,8])
        self.assertFalse({c.family for c in cases["fresh"]}&{c.family for c in signature_suite()})
        for group in cases.values():
            for case in group:
                self.assertEqual(verify(case.question,""),case.answer)

    def test_compatibility(self):
        before="def f(a,b=2): pass"
        after="def f(a,*,b=2): pass"
        outcomes=compare(before,after,{"demo.py":"f(1)\nf(1,2)\nf(*args)\nf()"},"f")
        self.assertEqual([r["status"] for r in outcomes],["compatible","breaking","unknown","already invalid"])
        self.assertEqual(outcomes[1]["line"],2)
        self.assertEqual(compare(before,"def f(b,a): pass",{"x":"f(1,2)"},"f")[0]["status"],"review")

    def test_replay(self):
        effects,trials=paired()
        data=json.loads(Path("evidence/transfer.json").read_text())
        self.assertEqual(effects,data["interaction"])
        self.assertEqual(json.loads(json.dumps(trials)),data["trials"])
        self.assertEqual(len(effects),54)
        self.assertEqual(len(trials),240)
        for a,b in zip(trials[::2],trials[1::2]):
            self.assertEqual(a["calls"],b["calls"])

    def test_memory_skip(self):
        def chat(s,p,t):
            return '{"guidance":"  OLD  "}' if t=="proposal" else "no"
        lesson=dict(fix={"guidance":"old","verify":False},repairs=0,regressions=0)
        run=optimize(CASES,chat,rounds=1,prior=[lesson])
        self.assertEqual(run["mutation_memory"]["saved_calls"],3)
        self.assertEqual(run["calls"],6)
        self.assertEqual(run["selected"],0)
        self.assertEqual(optimize(CASES,chat,rounds=1,prior=[lesson,dict(lesson,repairs=1)])["calls"],9)


class StoredLessons(TestCase):
    @patch("backend.provider.request",side_effect=simulated)
    def test_cross_run_only_same_suite(self, _):
        config=dict(model="qwen3:8b",rounds=1,budget=51,pairs=0,scorer="exact")
        for i in range(2):
            run=Run.objects.create(config=config)
            self.assertTrue(process_one())
            run.refresh_from_db()
            self.assertEqual(run.status,"completed",run.error)
            self.assertEqual(run.result["mutation_memory"]["saved_calls"],18*i)
        digest=check_suite(signature_suite())[2]
        self.assertFalse(mutation_history(config,"other"))
        self.assertFalse(mutation_history(dict(config,cloud=True),digest))
        self.assertFalse(mutation_history(dict(config,model="other"),digest))
        lesson=mutation_history(config,digest)[0]
        self.assertNotIn("reserved",lesson)
        self.assertNotIn("expected",lesson)
