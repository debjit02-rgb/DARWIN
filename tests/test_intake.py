import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from backend.intake import validate, digest


class Intake(TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.spec=dict(source="local fixture",revision="test",allowed=["prompt"],artifacts={})
        for key in ["starter","practice","harness","rules"]:
            self.add(key,key)
        for name,passed in [("baseline",False),("candidate",True)]:
            self.add(name+"_config",dict(prompt=name))
            self.add(name+"_results",dict(id="case",family="f",passed=passed,critical=True))

    def add(self,name,obj):
        file=self.root/name
        file.write_text(json.dumps(obj))
        self.spec["artifacts"][name]=dict(file=name,sha256=digest(file))
        (self.root/"manifest.json").write_text(json.dumps(self.spec))

    def test_no_implicit_official_status(self):
        report=validate(self.root)
        self.assertFalse(report["official"])
        self.assertEqual(report["delta"],1)

    def test_reject_changed_baseline(self):
        (self.root/"starter").write_text("changed")
        with self.assertRaises(ValueError): validate(self.root)

    def test_reject_other_mutations(self):
        self.add("candidate_config",dict(prompt="x",model="unapproved"))
        with self.assertRaises(ValueError): validate(self.root)
