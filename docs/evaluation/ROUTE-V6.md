# V6 candidate for independent evaluation

This is a frozen experimental policy. No V6 model outcome is known at freeze.

V6 changes only the bound-method instruction. V5 sometimes included optional names
or dropped mandatory ones. The new text asks for an independent default check on
each parameter and explicitly retains required keyword-only names. Ordinary
functions keep the original instruction, including those with a first argument
named self or cls. No signature parsing or output repair is used.

## Reproduce the freeze

Use a clean checkout at the supplied full engine revision, based on V5
`d145f07864a0d15e8b457d58150ed927c2259fcc`.

```sh
python -B -m tools.route_v6 | cmp - docs/evaluation/policy-v6.json
python -B -m unittest tests.test_route_v4 tools.test_route_v5 tools.test_route_v6
shasum -a 256 docs/evaluation/policy-v6.json tools/route_v6.py
```

| File | SHA-256 |
| --- | --- |
| docs/evaluation/policy-v6.json | 28a85be7095c424d10d74f17b0c29de214c2b73759b59d254507a569601ed871 |
| tools/route_v6.py | 61c73d2cdec340952182b7da0a2adc89789e5704cee4df5b86f8ee6c693f4ec1 |

## Evaluator contract

Use evaluation-v6 at `8e6a3c547584244835807603045f4f4fc6282808` and the
engine checkout on PYTHONPATH. Check the imported file paths, revision and
hashes before use. Run the existing prior.check() and route_v6.verified_policy().
The verified adapter returns tools.route_v6.system. The harness passes
system(question, "candidate") for V6 and keeps its existing comparator routes.
Submit the returned system message and the unmodified question once per arm.
Keep the pinned model, seed, budgets and schedule. Do not retry, parse or fall
back. Score complete matched responses offline with the existing veto separately
against original, V4 and V5. Keep raw drift separate from correctness drift.

The independent custodian published the salted commitment before this freeze.

```
9ab51d775be738c91e0cf9dedad59eff4e89c6dfab37ce1a9f2fe7e402c8beaa
```

The engine checks and scripted public fixtures validate wiring and veto behavior
only. Accuracy and regression counts require independent inference.
