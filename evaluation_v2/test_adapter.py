import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evaluation_v2 import paired
from integration.futureagi.run import run


class Adapter(unittest.TestCase):
    def test_commitment(self):
        with self.assertRaises(ValueError):
            paired.load(Path(__file__))

    def test_guard(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(ValueError):
            run(True)

    def test_budget(self):
        result = {"answer": "x", "requests": 2, "input_tokens": 1, "output_tokens": 3}
        with (
            patch(
                "subprocess.run",
                return_value=subprocess.CompletedProcess([], 0, json.dumps(result)),
            ),
            self.assertRaises(ValueError),
        ):
            paired.invoke(".", "candidate", 11, {"question": "fixture"}, "signature")

    def test_end_to_end(self):
        digest = json.loads(Path("evaluation/frozen.json").read_text())["digest"]
        with tempfile.TemporaryDirectory(dir="evaluation_v2") as tmp:
            repo = Path(tmp)
            paired.git(repo, "init", "-q")
            driver = repo / "darwin_predict.py"
            driver.write_text(f"""import json,sys,os
q=json.load(sys.stdin)
assert 'FI_SECRET_KEY' not in os.environ
binding=q['task']=='binding'
assert set(q)=={{'seed','task','arm'}}|({{'old','new','caller','symbol'}} if binding else {{'question'}})
val='left' if q['arm']=='control' else 'right'
print(json.dumps(dict(answer=val,requests=int(not binding),input_tokens=int(not binding),output_tokens=int(not binding),parser=False,model_digest={digest!r})))
""")
            paired.git(repo, "add", driver.name)
            paired.git(
                repo,
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=test@example.invalid",
                "-c",
                "commit.gpgsign=false",
                "commit",
                "-qm",
                "synthetic",
            )
            rev = paired.git(repo, "rev-parse", "HEAD")
            data = {
                "cases": [
                    {
                        "question": str(i),
                        "expected": v,
                        "domain": "fixture",
                        "variant": "test",
                        "root": i,
                    }
                    for i, v in enumerate(["left", "right", "right"])
                ],
                "compatibility": [
                    {
                        "old": "a",
                        "new": "b",
                        "caller": "c",
                        "symbol": "d",
                        "expected": "right",
                    }
                ],
            }
            m = paired.run(data, repo, rev, "signature")["metrics"]
            self.assertEqual((m["fixes"], m["losses"], m["regression_rate"]), (4, 2, 1))
            self.assertEqual(m["candidate"]["requests"], 6)
            self.assertEqual(
                paired.run(data, repo, rev, "binding")["metrics"]["candidate"][
                    "requests"
                ],
                0,
            )
            driver.write_text("modified")
            with self.assertRaises(ValueError):
                paired.check(repo, rev)

    def test_trace(self):
        r = json.loads(Path("research/v2/local.json").read_text())
        self.assertFalse(r["dashboard_verified"])
        self.assertEqual(len(r["experiment"]["spans"]), 7)
        self.assertEqual(len(r["diagnostic"]["spans"]), 15)
        self.assertEqual((r["before"], r["after_tool"]), (1, 3))
