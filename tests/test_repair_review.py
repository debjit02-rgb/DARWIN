"""Independently recount the public receipt and verify replay without Ollama."""

import json
from unittest import TestCase
from unittest.mock import patch

from backend.suite import signature_suite
from tests.test_audit import oracle
from tools.repair_review import CASES, LEDGER, run


class Review(TestCase):
    def test_public_labels(self):
        self.assertFalse(
            {c.question for c in CASES} & {c.question for c in signature_suite()}
        )
        for case in CASES:
            self.assertEqual(oracle(case.question), case.answer)

    def test_receipt(self):
        with patch("backend.provider.request", side_effect=AssertionError("network")):
            summaries = list(run(LEDGER))
        self.assertEqual(summaries, json.loads(LEDGER.with_suffix(".json").read_text()))
        rows = [json.loads(line) for line in LEDGER.read_text().splitlines()]
        self.assertEqual(len(rows), sum(s["calls"] for s in summaries))
        first = {}
        for s in summaries:
            seed = s["seed"]
            trial = [r for r in rows if r["key"][:2] == [seed, s["enabled"]]]
            self.assertEqual(len(trial), s["calls"])
            self.assertLessEqual(len(trial), 44)
            prefix = [(r["key"][2:], r["text"]) for r in trial[:21]]
            self.assertEqual(first.setdefault(seed, prefix), prefix)

            def hits(stage, cases, trial=trial):
                items = [r["text"].strip() for r in trial if r["key"][2] == stage]
                self.assertEqual(len(items) % len(cases), 0)
                return [
                    {c.key for c, answer in zip(cases, items[i:]) if answer == c.answer}
                    for i in range(0, len(items), len(cases))
                ]

            dev = hits("baseline", CASES[:10]) + hits("candidate", CASES[:10])
            self.assertEqual(list(map(len, dev)), s["scores"])
            self.assertEqual([sorted(d - dev[0]) for d in dev], s["gains"])
            self.assertEqual([sorted(dev[0] - d) for d in dev], s["regressions"])
            before, after = [
                hits("reserved_" + arm, CASES[10:])[0]
                for arm in ("baseline", "selected")
            ]
            self.assertEqual(s["reserved"], [len(before), len(after)])
            self.assertEqual(s["reserved_losses"], sorted(before - after))
            for attempt in s["attempts"]:
                if "candidate" in attempt:
                    kept = dev[attempt["candidate"]]
                    self.assertEqual(
                        attempt["outcome"] == "eligible",
                        (dev[attempt["parent"]] | set(attempt["gains"])) <= kept,
                    )
