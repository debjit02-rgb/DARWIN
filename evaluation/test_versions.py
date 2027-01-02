import json
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from evaluation.freeze import ARCHIVED_LOCK, LOCK, sha
from evaluation.predict import run


class Versions(unittest.TestCase):
    def test_unchanged_study(self):
        old = json.loads(ARCHIVED_LOCK.read_text())
        current = json.loads(LOCK.read_text())
        self.assertEqual(sha(ARCHIVED_LOCK), "2dfec8a8772e530be8319f23c5f5522540af9dd59582adfeaa30359165ab4575")
        self.assertEqual(current["archived_lock_sha256"], sha(ARCHIVED_LOCK))
        for key, value in old.items():
            if key != "sources":
                self.assertEqual(value, current[key])
        self.assertTrue(old["sources"].keys() <= current["sources"].keys())

    def test_engine_drift_denied_before_inference(self):
        def changed(path):
            return "modified" if path == Path("backend/engine.py") else sha(path)
        with TemporaryDirectory() as folder, patch("evaluation.predict.sha", side_effect=changed):
            with self.assertRaisesRegex(ValueError, "Frozen implementation changed"):
                run(Path(folder))

    def test_prior_runtime_preserved(self):
        previous = Path("evaluation/runtime.json")
        self.assertEqual(sha(previous), "110d07aa5959e20feaf9e45414914b673302dc2fd57e4241481080e1032ae4e2")
        old, new = (json.loads(path.read_text()) for path in (previous, LOCK))
        sources = old.pop("sources")
        current = new.pop("sources")
        self.assertEqual(old, new)
        self.assertTrue(sources.keys() <= current.keys())
        self.assertEqual({path for path in sources if sources[path] != current[path]},
                         {"backend/audit.py", "backend/engine.py", "backend/memory.py"})

    def test_release_lock_preserved(self):
        previous = Path("evaluation/runtime-release-v2.json")
        self.assertEqual(sha(previous), "c3ee4cb2341620353ff256ddb53080735febde3216012e1252e2301bf8acbe14")
        old, new = (json.loads(path.read_text()) for path in (previous, Path("evaluation/runtime-repair-v3.json")))
        sources, current = old.pop("sources"), new.pop("sources")
        self.assertEqual(old, new)
        self.assertEqual(sources.keys(), current.keys())
        self.assertEqual({key for key in sources if sources[key] != current[key]},
                         {"backend/audit.py", "backend/engine.py"})

    def test_export_lock_preserves_repair(self):
        previous = Path("evaluation/runtime-repair-v3.json")
        self.assertEqual(sha(previous), "5438b92293eb051b63764024aa2dbbbbeadc3c2fb77d32db6bac05b6c67fccc1")
        old, new = (json.loads(path.read_text()) for path in (previous, LOCK))
        sources, current = old.pop("sources"), new.pop("sources")
        self.assertEqual(old, new)
        self.assertEqual(current.keys() - sources.keys(), {"backend/export_review.py"})
        self.assertEqual({key for key in sources if sources[key] != current[key]},
                         {"backend/bundle.py", "backend/memory.py"})
