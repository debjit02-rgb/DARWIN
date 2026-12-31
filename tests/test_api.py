import json
from unittest.mock import patch
from django.test import TestCase, Client
from backend.management.commands.worker import process_one
from backend.models import Run


def simulated(route, data=None, **kwargs):
    if route == "tags":
        return {"models":[{"name":"qwen3:8b"}]}
    output = '{"guidance":"Check default parameters","verify":true}' if "format" in data else "(none)"
    return {"done":True, "message":{"content":output}, "eval_count":1}


class ApiTests(TestCase):
    def post(self, config):
        return self.client.post("/api/runs", config, content_type="application/json")

    @patch("backend.provider.request", side_effect=simulated)
    def test_flow(self, req):
        self.assertEqual(self.client.get("/api/health").json()["models"], ["qwen3:8b"])
        queued = self.post({"rounds":1, "budget":51})
        self.assertEqual(queued.status_code,202)
        path = "/api/runs/" + queued.json()["id"]
        self.assertEqual(self.client.get(path+"/policy").status_code,409)
        self.assertTrue(process_one())
        self.assertFalse(process_one())
        finished = self.client.get(path).json()
        self.assertEqual(finished["status"], "completed",finished["error"])
        self.assertEqual(finished["result"]["calls"],51)
        self.assertEqual(finished["result"]["tokens"]["output"],51)
        self.assertEqual(len(self.client.get("/api/runs").json()["runs"]),1)
        exported=self.client.get(path+"/policy").json()
        self.assertNotIn("evidence",exported)
        self.assertIn("system",exported)

    def test_validation(self):
        for obj in [{"model":"unknown"},{"budget":1},{"url":"other"},{"rounds":True},[]]:
            self.assertEqual(self.post(obj).status_code,400)
        self.assertFalse(Run.objects.exists())

    @patch("backend.provider.request",side_effect=ConnectionRefusedError)
    def test_offline(self, req):
        self.post({})
        process_one()
        self.assertEqual(Run.objects.get().status,"failed")

    @patch("backend.provider.request", side_effect=simulated)
    def test_csrf(self,req):
        client=Client(enforce_csrf_checks=True)
        self.assertEqual(client.post("/api/runs",{},content_type="application/json").status_code,403)
        token=client.get("/api/health").json()["csrf"]
        self.assertEqual(client.post("/api/runs", {},content_type="application/json",
                                     HTTP_X_CSRFTOKEN=token).status_code,202)
