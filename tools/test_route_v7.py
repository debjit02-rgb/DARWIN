"""Public and scripted tests only. No calls to a model."""
from hashlib import sha256
import unittest
from unittest.mock import patch

from tools import route_v4 as v4, route_v5 as v5, route_v7 as v7, screen_v7


def record(split, sig, expected, before, after, header=v4.BOUND):
    q = header + sig
    def response(router, raw, usage):
        return dict(raw=raw, input=usage, output=3, failure=None,
                    digest=screen_v7.DIGEST, version="0.40.21",
                    system_hash=screen_v7.prompt_hash(q, router),
                    question_hash=sha256(q.encode()).hexdigest())
    return dict(split=split, root=sig.split("(")[0], question=q, expected=expected,
                v5=response(v5, before, 50), v7=response(v7, after, 55))


def public_rows():
    rows = []
    for split, a, b in (("dev", "notify", "insert"), ("validation", "emit", "save")):
        rows.extend([
            record(split, a+"(self, key, active=False)", "self, key",
                   "self, key", "self, key", v4.FUNCTION),
            record(split, b+"(obj, /, *xs, key)", "key", "key", "key"),
            record(split, b+"(obj, /, *xs, key, page=None)", "key", "key, page", "key"),
            record(split, b+"(obj, /, *xs, key, page)", "key, page", "key, page", "key, page"),
        ])
    return rows


def inputs(rows):
    cases = [{k: r[k] for k in ("split", "root", "question", "expected")} for r in rows]
    responses = {sha256(r["question"].encode()).hexdigest(): {"v5": r["v5"], "v7": r["v7"]}
                 for r in rows}
    return cases, dict(options=screen_v7.OPTIONS.copy(), responses=responses)


def run_screen(rows):
    return screen_v7.screen(*inputs(rows))


class RouterTests(unittest.TestCase):
    def test_only_default_bound_route(self):
        current = v7.verified_policy()
        for sig in ["put(ctx, version=None, *, ref)", "f(cls, *, y: int=3, z)",
                    "g(rec, /, *, mask=False, **config)"]:
            bound = v4.BOUND + sig
            self.assertEqual(v7.system(bound, "candidate"), current["candidate"])
            self.assertNotEqual(v7.system(bound, "candidate"), v5.PROMPT)
            self.assertEqual(v7.system(bound, "control"), current["control"])
            for q in (v4.FUNCTION + sig, bound.lower(), " " + bound):
                self.assertEqual(v7.system(q, "candidate"), v5.system(q, "candidate"))
        self.assertEqual(v7.system(v4.BOUND + "f(ctx, *, key)", "candidate"), v5.PROMPT)
        self.assertIs(v7.review, v4.review)

    def test_bad_inputs_and_manifest(self):
        for q, arm in [(None, "candidate"), ("a", "v7")]:
            with self.assertRaises(ValueError):
                v7.system(q, arm)
        with patch.object(v7, "PATH") as path:
            path.read_bytes.return_value = b"{}"
            with self.assertRaises(ValueError):
                v7.system(v4.BOUND + "f(r, x=0)", "candidate")


class ScreenTests(unittest.TestCase):
    def test_clean_gain_and_tokens(self):
        report = run_screen(public_rows())
        self.assertTrue(report["ready_for_blind_test"])
        for result in report["splits"].values():
            self.assertEqual(result["routes"]["target_fixes"], 1)
            self.assertEqual(result["extra_tokens_per_fix"], 20)

    def test_validation_regression_vetoes(self):
        rows = public_rows()
        rows.append(record("validation", "save(ctx, x=1)", "(none)", "(none)", "x"))
        self.assertFalse(run_screen(rows)["ready_for_blind_test"])

    def test_no_credit_for_correctness_drift(self):
        rows = public_rows()
        rows[1]["v5"]["raw"] = "wrong"
        result = run_screen(rows)["splits"]["dev"]
        self.assertTrue(result["review"]["passes_regression_check"])
        self.assertEqual(result["routes"]["correctness_drift"], 1)
        self.assertFalse(result["passed"])

    def test_missing_group_or_no_gain(self):
        self.assertFalse(run_screen(public_rows()[1:])["ready_for_blind_test"])
        rows = public_rows()
        rows[-2]["v7"]["raw"] = "key, page"
        self.assertFalse(run_screen(rows)["ready_for_blind_test"])

    def test_inventory_and_runtime(self):
        cases, ledger = inputs(public_rows())
        ledger["options"]["seed"] = 99
        with self.assertRaises(ValueError):
            screen_v7.screen(cases, ledger)
        cases, ledger = inputs(public_rows())
        ledger["responses"].popitem()
        with self.assertRaises(ValueError):
            screen_v7.screen(cases, ledger)
        with self.assertRaises(ValueError):
            screen_v7.unique([("v7", {}), ("v7", {})])

    def test_invalid_evidence(self):
        for field, value in [("failure", "timeout"), ("system_hash", "wrong"),
                             ("digest", "small-model"), ("version", "wrong"),
                             ("question_hash", "wrong"), ("input", None), ("raw", "")]:
            rows = public_rows()
            rows[2]["v7"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                run_screen(rows)

    def test_split_overlap_and_duplicates(self):
        rows = public_rows()
        for bad in [rows[:4], rows + rows[:1], [*rows[:-1], dict(rows[-1], root=rows[0]["root"])]]:
            with self.assertRaises(ValueError):
                run_screen(bad)
