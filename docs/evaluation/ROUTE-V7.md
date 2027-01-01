# V7 public preflight

This is a candidate for testing. It has no measured Qwen score at freeze.

V5 is the parent. In the [V6 diagnostic](https://github.com/debjit02-rgb/DARWIN/blob/f08a4f43a52422d747e592aab872625b1573ec59/research/v6/failures.json),
97 V5 misses included a defaulted parameter. Failure categories overlap. The
published totals do not tell us how many errors this change should fix.

Only an exact bound-method header with a literal equals sign gets an extra
instruction. It asks for parameter names only and excludes defaults without
dropping later required keywords. This is a text routing heuristic. An equals
sign in an annotation can also activate it. All other bound questions get V5.
Functions keep the original prompt. Questions and answers are never rewritten.
There is one call per arm per case, no parser, no repair and no fallback.

## Verify the engine checkout

```sh
python -B -m unittest tests.test_route_v4 tools.test_route_v5 tools.test_route_v7
python -B -m tools.route_v7 | cmp - docs/evaluation/policy-v7.json
shasum -a 256 docs/evaluation/policy-v7.json tools/route_v7.py
```

| Path | SHA-256 |
|---|---|
| docs/evaluation/policy-v7.json | 34bba6b6d2107403048d48701ecb6f6c863621cd7a80b8c4d2182148027d9402 |
| tools/route_v7.py | 450172a5c94a10bf78283ec4a684e69a560e3ea9edf6d54dcad92fd7f1121af8 |

## Public run only

Pin the engine revision and import both routers from that same clean checkout.
Call `tools.route_v5.system(question, "candidate")` for V5 and
`tools.route_v7.system(question, "candidate")` for V7. The control arm in
either router returns the original instruction. Keep the original control
analysis separate. Use the V6 Qwen2.5 7B digest and Ollama 0.40.21 settings.
Interleave arms. Checkpoint each response. Never repeat an already recorded
call or infer a missing label from model output.

Freeze the complete public case inventory before inference. Use independent
roots for development and validation. Each split needs both callable types.
Include both targeted and unchanged methods. Evaluate the fixed policy once
on validation. Do not select another version using those validation results.

The offline check accepts two JSON files.

- cases.json is a list of objects containing split (dev or validation), root
  (stable string or integer), question (verbatim), and expected (exact label).
- ledger.json contains options and responses. Use temperature 0, num_predict 100,
  seed 42, num_ctx 4096. Key responses by lowercase SHA-256 of the UTF-8
  question. Each entry maps v5 and v7 to their respective public
  [call results](https://github.com/debjit02-rgb/DARWIN/blob/2b5b4e4d70557dfafa618591d011ee48239ec0db/evaluation_v6/local.py)
  with raw, input, output, failure, digest, version, question_hash and system_hash.
  The evaluator must independently verify model identity, settings and schedule.

```sh
python -B -m tools.screen_v7 cases.json ledger.json
```

Exit 0 means both public splits have targeted fixes, zero losses and no
correctness change on identical prompts. Exit 1 means keep V5 as the
development comparator. Exit 2 means invalid or incomplete evidence. A
public pass only supports a fresh independent evaluation. No private data
belongs in the public preflight. No production or official score is implied.
