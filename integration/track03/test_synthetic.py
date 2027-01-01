"""Offline synthetic contract checks. No organizer data or model calls."""

import json
import subprocess
import sys
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

from backend.benchmark import import_pairs
from backend.intake import validate


def synthetic_rows(outcomes):
    """Emit DARWIN's local normalization format, not a contest format."""
    return "".join(
        json.dumps({
            "id": "synthetic-" + name,
            "family": "mock",
            "passed": passed,
            "critical": name == "broken",
        }) + "\n"
        for name, passed in outcomes
    )


class SyntheticIntakeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="darwin-synthetic-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.manifest = {
            "source": "synthetic://darwin/track03",
            "revision": "synthetic-v1",
            "allowed": ["synthetic_setting"],
            "artifacts": {},
        }
        self.payloads = {
            "starter": "SYNTHETIC inert placeholder",
            "practice": "SYNTHETIC practice placeholder",
            "harness": "SYNTHETIC no scoring code",
            "rules": "SYNTHETIC allow synthetic_setting only",
            "baseline_config": json.dumps({"synthetic_setting": "a", "fixed": 1}),
            "candidate_config": json.dumps({"synthetic_setting": "b", "fixed": 1}),
            "baseline_results": synthetic_rows([
                ("fixed", False), ("broken", True), ("stable", True)
            ]),
            # Different order and equal totals deliberately exercise matching by ID.
            "candidate_results": synthetic_rows([
                ("stable", True), ("fixed", True), ("broken", False)
            ]),
        }

    def pin(self):
        for role, content in self.payloads.items():
            raw = content.encode("utf-8")
            (self.root / role).write_bytes(raw)
            self.manifest["artifacts"][role] = {
                "file": role, "sha256": sha256(raw).hexdigest()
            }
        self.write_manifest()

    def write_manifest(self):
        (self.root / "manifest.json").write_text(
            json.dumps(self.manifest, sort_keys=True), encoding="utf-8"
        )

    def test_synthetic_cli_and_import(self):
        self.pin()
        paired = import_pairs(self.root / "baseline_results", self.root / "candidate_results")
        report = validate(self.root)
        self.assertEqual(paired, {key: report[key] for key in paired})
        self.assertIs(report["official"], False)
        self.assertEqual(report["revision"], "synthetic-v1")
        self.assertEqual(report["changed"], ["synthetic_setting"])
        self.assertEqual(report["total"], 3)
        self.assertEqual((report["baseline"], report["candidate"], report["delta"]), (2, 2, 0))
        self.assertEqual(report["wins"], ["synthetic-fixed"])
        self.assertEqual(report["losses"], ["synthetic-broken"])
        self.assertEqual(report["critical"], ["synthetic-broken"])
        self.assertEqual(report["manifest_sha256"],
                         sha256((self.root / "manifest.json").read_bytes()).hexdigest())
        process = subprocess.run(
            [sys.executable, "-B", "-m", "backend.intake", str(self.root)],
            cwd=Path(__file__).resolve().parents[2],
            check=True, capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(json.loads(process.stdout), report)

    def test_reject_modified_artifact(self):
        self.pin()
        (self.root / "practice").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "practice"):
            validate(self.root)

    def test_reject_reused_artifact(self):
        self.pin()
        files = self.manifest["artifacts"]
        files["practice"] = files["starter"]
        self.write_manifest()
        with self.assertRaisesRegex(ValueError, "own file"):
            validate(self.root)

    def test_reject_unconfirmed_permissions(self):
        self.manifest["allowed"] = []
        self.pin()
        with self.assertRaisesRegex(ValueError, "allowlist"):
            validate(self.root)

    def test_reject_disallowed_change(self):
        self.payloads["candidate_config"] = json.dumps({"synthetic_setting": "b", "fixed": 2})
        self.pin()
        with self.assertRaisesRegex(ValueError, "unapproved"):
            validate(self.root)

    def test_reject_identical_configs(self):
        self.payloads["candidate_config"] = self.payloads["baseline_config"]
        self.pin()
        with self.assertRaisesRegex(ValueError, "Missing or unapproved"):
            validate(self.root)

    def test_reject_duplicate_ids(self):
        self.payloads["candidate_results"] += synthetic_rows([("stable", True)])
        self.pin()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate(self.root)

    def test_reject_missing_case(self):
        self.payloads["candidate_results"] = synthetic_rows([("stable", True)])
        self.pin()
        with self.assertRaisesRegex(ValueError, "Unpaired"):
            validate(self.root)

    def test_reject_changed_metadata(self):
        rows = [json.loads(line) for line in self.payloads["candidate_results"].splitlines()]
        for field, value in (("family", "different"), ("critical", True)):
            with self.subTest(field=field):
                updated = [dict(rows[0], **{field: value}), *rows[1:]]
                self.payloads["candidate_results"] = "".join(json.dumps(r) + "\n" for r in updated)
                self.pin()
                with self.assertRaisesRegex(ValueError, "Unpaired"):
                    validate(self.root)

    def test_reject_non_boolean_results(self):
        self.payloads["candidate_results"] = synthetic_rows([("stable", 1)])
        self.pin()
        with self.assertRaisesRegex(ValueError, "Invalid"):
            validate(self.root)


if __name__ == "__main__":
    unittest.main()
