import unittest
from unittest.mock import patch
from backend.engine import optimize, decode, InvalidProposal
from backend.provider import Ollama
from backend.suite import Example, check_suite, signature_suite

CASES = [Example("a","dev","plain","yes",True), Example("b","dev","hard","yes"),
         Example("c","dev","harder","yes"), Example("d","hold","hidden","SECRET",reserved=True)]


class EngineTests(unittest.TestCase):
    def test_regression_and_isolation(self):
        prompts = []
        def chat(system, prompt, stage):
            if stage == "proposal":
                prompts.append(prompt)
                return '{"guidance":"new rule","verify":true}'
            return "yes" if (prompt == "plain") != ("new rule" in system) else "no"
        r = optimize(CASES, chat, rounds=1, budget=9)
        self.assertEqual(r["selected"], 0)
        self.assertEqual(r["candidates"][1]["blockers"], ["a"])
        self.assertNotIn("SECRET", prompts[0])
        self.assertNotIn("hidden", prompts[0])
        self.assertEqual(r["calls"], 9)

    def test_duplicate_and_invalid(self):
        answers = iter(['bad', '{"guidance":"x"}', '{"guidance":"X"}'])
        r = optimize(CASES, lambda s,p,t: next(answers) if t=="proposal" else "yes")
        self.assertEqual(len(r["rejected"]), 2)
        self.assertEqual(r["selected"], 0)

    def test_budget_and_parents(self):
        answers = iter(['{"guidance":"x"}','{"guidance":"y"}','{"guidance":"z"}'])
        r = optimize(CASES, lambda s,p,t: next(answers) if t=="proposal" else "yes",
                     rounds=6, budget=17)
        self.assertEqual(r["calls"],17)
        self.assertEqual(r["stop_reason"], "call_limit")
        self.assertEqual(r["candidates"][-1]["parents"], [0,1])
        with self.assertRaises(ValueError):
            optimize(CASES, None, budget=8)

    def test_input_checks(self):
        for text in ['[]', '{"guidance":"x","code":"x"}', '{"guidance":"x","verify":1}']:
            with self.assertRaises(InvalidProposal):
                decode(text)
        with self.assertRaises(ValueError):
            check_suite(CASES + CASES)
        self.assertEqual(len(signature_suite()),25)

    @patch("backend.provider.request")
    def test_ollama_format(self, req):
        req.return_value = dict(done=True, message=dict(content="yes"), eval_count=4)
        client=Ollama("qwen3:8b")
        self.assertEqual(client("task","question","proposal"),"yes")
        self.assertEqual(req.call_args.args[1]["format"],"json")
        self.assertEqual(client.tokens["output"],4)
        self.assertNotIn("format", (client("task","question","baseline"),req.call_args.args[1])[1])


class StructuredTests(unittest.TestCase):
    def test_identifiers(self):
        from backend.provider import signature_text
        self.assertEqual(signature_text('{"names":[]}'),"(none)")
        self.assertEqual(signature_text('{"names":["a","b"]}'),"a, b")
        for example in ['null','{}','{"names":"a"}','{"names":["a","a"]}',
                        '{"names":["yield"]}','{"names":["a()"]}', 'none']:
            self.assertEqual(signature_text(example),"[invalid response]")

    @patch("backend.provider.request")
    def test_schema(self, req):
        from backend.provider import SIGNATURE_SCHEMA
        req.return_value = {"done":True,"message":{"content":'{"names":["arg"]}'}}
        client = Ollama("qwen3:0.6b")
        self.assertEqual(client("system","input","candidate"),"arg")
        self.assertEqual(req.call_args.args[1]["format"],SIGNATURE_SCHEMA)
        client("system","input","proposal")
        self.assertEqual(req.call_args.args[1]["format"],"json")
