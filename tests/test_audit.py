import ast
import io
import json
import zipfile
from unittest import TestCase
from unittest.mock import patch

from django.test import TestCase as DatabaseTest
from backend.audit import twins, run_audit, classify
from backend.suite import signature_suite
from backend.models import Run, CaseHistory
from backend.management.commands.worker import process_one


def oracle(question):
    bound = question.startswith("Callable type: bound")
    signature = question.split("Signature: ")[1]
    args = ast.parse("def " + signature + ": pass").body[0].args
    names = args.posonlyargs + args.args
    names = names[int(bound):len(names)-len(args.defaults)]
    names += [x for x, default in zip(args.kwonlyargs,args.kw_defaults) if default is None]
    return ", ".join(x.arg for x in names) or "(none)"


def improved(system, prompt, stage):
    if stage == "proposal":
        return '{"guidance":"Parse the declaration","verify":true}'
    return oracle(prompt) if "Parse the declaration" in system else "unknown"


class TwinTests(TestCase):
    def test_oracle(self):
        for case in signature_suite():
            if case.reserved:
                with self.assertRaises(ValueError):
                    twins(case)
                continue
            same, different = twins(case)
            self.assertEqual(same.answer,case.answer)
            self.assertNotEqual(same.answer,different.answer)
            for item in (same,different):
                self.assertEqual(oracle(item.question),item.answer)

    def test_counts(self):
        events = []
        report = run_audit(signature_suite(), improved, budget=63, pairs=3, emit=events.append)
        self.assertEqual(report["calls"],63)
        self.assertEqual(report["stress"]["selected"],3)
        self.assertEqual(report["stress"]["baseline"],0)
        self.assertEqual(len(events),63)
        self.assertEqual(events[-1]["budget"],63)
        self.assertEqual(len(report["autopsy"][1]["comparisons"][0]["fixed"]),18)
        with self.assertRaises(ValueError):
            run_audit(signature_suite(), improved, budget=62, pairs=3)

    def test_diagnosis(self):
        for data, result in [("b, a","order"),("a,b","format"),("a","missing"),
                             ("a, b, c","extra"),("x","other")]:
            self.assertEqual(classify("a, b",data),result)


class ReleaseTests(DatabaseTest):
    def start(self, pairs=1, budget=55):
        return self.client.post("/api/runs",dict(pairs=pairs,budget=budget,rounds=1),
                                content_type="application/json")

    def test_limits(self):
        for args in [(True,55), (1,54), (-1,96),(19,256)]:
            self.assertEqual(self.start(*args).status_code,400)

    @patch("backend.provider.Ollama.__call__", side_effect=improved)
    def test_download(self, chat):
        path = "/api/runs/" + self.start().json()["id"]
        process_one()
        response = self.client.get(path+"/agent.zip")
        self.assertEqual(response.status_code,200)
        with zipfile.ZipFile(io.BytesIO(response.content)) as z:
            self.assertEqual(set(z.namelist()),{"agent.py","provider.py","cloud.py","policy.json","README.txt"})
            compile(z.read("agent.py"), "agent.py", "exec")
            self.assertNotIn("expected",json.loads(z.read("policy.json")))
        memory = self.client.get(path+"/memory").json()["cases"]
        self.assertEqual(len(memory),18)
        self.assertFalse(any(row["key"].startswith(("pathlib/", "random/")) for row in memory))

    def test_memory(self):
        for predict in (improved, lambda *args: "unknown", improved):
            path = "/api/runs/" + self.start().json()["id"]
            with patch("backend.provider.Ollama.__call__", side_effect=predict):
                process_one()
            if predict is not improved:
                self.assertEqual(self.client.get(path+"/agent.zip").status_code,409)
                data = self.client.get(path).json()["result"]
                self.assertEqual(len(data["memory"]["recurrences"]),18)
        self.assertEqual(CaseHistory.objects.filter(passes=2,failures=1).count(),18)
        self.assertEqual(len(self.client.get(path).json()["result"]["memory"]["recoveries"]),18)

    def test_reserved_regression_blocks_agent(self):
        def regressed(system, question, stage):
            if stage == "reserved_baseline":
                return oracle(question)
            if stage == "reserved_selected":
                return "incorrect"
            return improved(system,question,stage)
        with patch("backend.provider.Ollama.__call__", side_effect=regressed):
            path = "/api/runs/" + self.start().json()["id"]
            process_one()
        self.assertEqual(self.client.get(path + "/policy").status_code,200)
        self.assertIn("Reserved regressions",self.client.get(path + "/agent.zip").json()["reasons"])

    def test_stress_regression_blocks_agent(self):
        def brittle(system, question, stage):
            if stage == "stress_selected":
                return "unknown"
            return improved(system,question,stage)
        with patch("backend.provider.Ollama.__call__", side_effect=brittle):
            path = "/api/runs/" + self.start().json()["id"]
            process_one()
        self.assertIn("Unresolved stress cases",self.client.get(path + "/agent.zip").json()["reasons"])

    def test_atomic_history(self):
        with patch("backend.provider.Ollama.__call__", side_effect=improved):
            self.start()
            with patch("backend.memory.CaseHistory.save", side_effect=ValueError):
                process_one()
        self.assertFalse(CaseHistory.objects.exists())
        self.assertEqual(Run.objects.get().status,"failed")
