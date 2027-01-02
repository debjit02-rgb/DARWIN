from unittest.mock import patch
from django.test import TestCase
from backend.management.commands.worker import process_one
from backend.release import stability
from backend.suite import signature_suite
from tests.test_audit import improved, oracle


class Decisions(TestCase):
    def trial(self, wins, losses=()):
        families = {c.question:c.family for c in signature_suite() if c.reserved}
        def chat(system, prompt, stage):
            if stage.startswith("reserved_"):
                allowed = losses if stage == "reserved_baseline" else wins
                return oracle(prompt) if families[prompt] in allowed else "wrong"
            return improved(system, prompt, stage)
        path = "/api/runs/" + self.client.post("/api/runs", {
            "rounds":1, "pairs":1, "budget":55}, content_type="application/json").json()["id"]
        with patch("backend.provider.Ollama.__call__", side_effect=chat) as model:
            process_one()
        self.assertEqual(model.call_count, 55)
        data = self.client.get(path).json()["result"]
        self.assertEqual(data["selected"], 1)
        policy = self.client.get(path + "/policy").json()
        release = data["release"]
        self.assertEqual(policy["policy"], data["candidates"][release["effective"]]["policy"])
        self.assertEqual(policy["release_action"], release["action"])
        self.assertEqual(self.client.get(path+"/agent.zip").status_code,
                         409 if release["reasons"] else 200)
        return data

    def test_one_family_cannot_carry_release(self):
        result = self.trial({"random"})
        self.assertEqual(result["release"]["action"], "rollback")
        self.assertEqual(result["release"]["effective"], 0)
        self.assertEqual(result["release"]["stability"]["worst_remaining_gain"], 0)

    def test_net_gain_does_not_erase_losses(self):
        r = self.trial({"random"}, {"pathlib"})
        self.assertIn("Reserved regressions", r["release"]["reasons"])
        self.assertEqual(r["release"]["effective"], 0)

    def test_robust_and_corrupt_evidence(self):
        r = self.trial({"random", "pathlib"})
        self.assertEqual(r["release"]["action"], "accept")
        self.assertEqual(r["release"]["effective"], 1)
        evidence = r["reserved"]
        evidence["after"].reverse()
        self.assertTrue(stability(evidence)["stable"])
        evidence["after"][0] = evidence["after"][1]
        self.assertFalse(stability(evidence)["stable"])

    def test_stored_approval_is_not_a_capability(self):
        from copy import deepcopy
        from backend.bundle import archive, manifest
        from backend.models import Run
        from backend.engine import Policy

        original = self.trial({"random", "pathlib"})
        run = Run.objects.get()
        for field, value in (("reserved", None), ("reserved", {}),
                             ("stress", None), ("selected", -1), ("candidates", [])):
            with self.subTest(field=field, value=value):
                run.result = dict(deepcopy(original), **{field: value})
                self.assertEqual(manifest(run)["policy"], vars(Policy()))
                with self.assertRaises(ValueError):
                    archive(run)
        for section, key in (("stress", "evidence"), ("stress", "losses")):
            run.result = deepcopy(original)
            del run.result[section][key]
            self.assertEqual(manifest(run)["release_action"], "rollback")
        run.result = deepcopy(original)
        del run.result["candidates"][1]["policy"]
        self.assertEqual(manifest(run)["release_action"], "rollback")
        for key, value in (("losses", {}), ("baseline", False), ("after", None)):
            run.result = deepcopy(original)
            run.result["reserved"][key] = value
            self.assertEqual(manifest(run)["release_action"], "rollback")
            with self.assertRaises(ValueError):
                archive(run)
