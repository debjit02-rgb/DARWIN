import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path

from tools.pin_starter import ROLES, fingerprint


class PinTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.manifest = self.root / "manifest.json"
        self.data = dict(source="synthetic", revision="fixture-1", artifacts={})
        for role in ROLES:
            (self.root / role).write_bytes(role.encode())
            self.data["artifacts"][role] = dict(file=role, sha256=hashlib.sha256(role.encode()).hexdigest())
        self.save()

    def save(self):
        self.manifest.write_text(json.dumps(self.data))

    def test_stable_when_results_added(self):
        before = fingerprint(self.root)
        self.data["artifacts"]["baseline_results"] = {}
        self.save()
        self.assertEqual(before, fingerprint(self.root))
        self.data["revision"] = "new"
        self.save()
        self.assertNotEqual(before, fingerprint(self.root))

    def test_changed(self):
        (self.root / "practice").write_text("changed")
        with self.assertRaises(ValueError):
            fingerprint(self.root)

    def test_missing(self):
        (self.root / "rules").unlink()
        with self.assertRaises(ValueError):
            fingerprint(self.root)

    def test_aliases(self):
        path = self.root / "rules"
        self.data["artifacts"]["rules"]["sha256"] = self.data["artifacts"]["starter"]["sha256"]
        self.save()
        for link in (os.link, os.symlink):
            path.unlink()
            link(self.root / "starter", path)
            with self.assertRaises(ValueError):
                fingerprint(self.root)
