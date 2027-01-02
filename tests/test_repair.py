import json
from unittest import TestCase
from unittest.mock import patch

from django.test import TestCase as DatabaseTest
from backend.engine import optimize
from backend.management.commands.worker import process_one
from backend.models import Run
from tests.test_engine import CASES
from tests.test_audit import oracle


class RepairTests(TestCase):
    def trial(self, answer="fixed", repair=True, rounds=2, budget=13, adaptive=False):
        proposals = []
        def chat(system, prompt, stage):
            if stage == "proposal":
                self.assertNotIn("hidden", prompt)
                self.assertNotIn("SECRET", prompt)
                proposals.append(json.loads(prompt))
                return json.dumps({"guidance":"bad" if len(proposals)==1 else answer})
            if stage.startswith("reserved"):
                return "SECRET"
            hits = {"bad":{"hard"}, "fixed":{"plain","hard"},
                    "trade":{"plain","harder"}, "again":{"harder"}}
            return "yes" if prompt in hits.get(system.splitlines()[0], {"plain"}) else "no"
        return optimize(CASES, chat, rounds=rounds, budget=budget, adaptive=adaptive,
                        repair=repair), proposals

    def test_targeted_repair(self):
        result, prompts = self.trial()
        self.assertEqual(result["calls"],13)
        self.assertEqual(result["selected"],2)
        self.assertEqual(prompts[1]["development_mistakes"][0]["question"],"plain")
        self.assertEqual(prompts[1]["preserve_inputs"],["hard"])
        self.assertEqual(result["repair"]["attempts"][0]["outcome"],"eligible")
        self.assertEqual(result["candidates"][2]["parents"],[0])

    def test_no_silent_trade_or_duplicate(self):
        for answer, status in [("trade","rejected"), ("again","rejected"), ("bad","invalid")]:
            with self.subTest(answer=answer):
                result, _ = self.trial(answer)
                self.assertEqual(result["selected"],0)
                self.assertEqual(result["repair"]["attempts"][0]["outcome"],status)

    def test_cap_and_round_limit(self):
        for rounds, cap, why in [(1,13,"round_limit"), (2,12,"call_limit")]:
            result, prompts = self.trial(rounds=rounds, budget=cap)
            self.assertEqual(result["repair"]["deferred"],why)
            self.assertEqual(len(prompts),1)
            self.assertEqual(result["calls"],9)
        result, prompts = self.trial(repair=False)
        self.assertNotIn("repair",result)
        self.assertNotIn("rejected_strategy",prompts[1])

    def test_partial_observations_and_no_recursive_repair(self):
        result, prompts = self.trial(adaptive=True,budget=11)
        self.assertEqual(result["calls"],11)
        self.assertEqual(prompts[1]["preserve_inputs"],[])
        self.assertEqual(result["selected"],1)
        result, prompts = self.trial("again",adaptive=True,budget=17,rounds=3)
        self.assertEqual(result["repair"]["attempts"][0]["outcome"],"stopped")
        self.assertNotIn("rejected_strategy", prompts[2])


class RepairWorkerTests(DatabaseTest):
    def test_api_and_release_checks(self):
        def submit(value):
            return self.client.post("/api/runs",dict(rounds=2, budget=74, pairs=1,
                                    repair=value),content_type="application/json")
        self.assertEqual(submit("true").status_code,400)
        self.assertEqual(submit(True).status_code,202)
        def chat(system, question, stage):
            if stage=="proposal":
                return json.dumps({"guidance":"restored" if "rejected_strategy" in json.loads(question) else "broken"})
            if stage=="reserved_selected":
                return "wrong"
            if stage=="baseline" and "run(policy)" not in question:
                return "wrong"
            if stage=="candidate" and system.startswith("broken") and "run(policy)" in question:
                return "wrong"
            return oracle(question)
        with patch("backend.provider.Ollama.__call__",side_effect=chat) as model:
            process_one()
        run = Run.objects.get()
        self.assertEqual(run.status,"completed",run.error)
        self.assertEqual(model.call_count,74)
        self.assertEqual(run.result["selected"],2)
        self.assertEqual(run.result["release"]["action"],"rollback")
        self.assertEqual(self.client.get(f"/api/runs/{run.pk}/agent.zip").status_code,409)
