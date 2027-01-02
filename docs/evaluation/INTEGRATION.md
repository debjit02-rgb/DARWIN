# Engine handoff

The original study belongs to the source version in `evaluation/frozen.json`. Keep that file, the CSV and the independent report immutable. `evaluation/runtime.json` records the integrated source hashes separately, retaining the original study base, model, seeds, rules and policy ledger. Replaying the archive does not measure the updated optimizer.

The active release runtime is pinned separately in `evaluation/runtime-release-v2.json`. Its source changes cover adaptive budgeting, worker history and release checks. Both earlier locks remain unchanged. `evaluation.paired_replay` checks the original report against its own `frozen.json` digest. Run `python -B -m evaluation.freeze` to verify the current development ledger without new calls. Do not overwrite a mismatched lock.

Use Python 3.12 with the dependencies from evaluation/requirements.txt in the project root.

    python -B -m unittest discover -s evaluation
    python -B -m unittest discover -s integration/track03
    python -B -m evaluation.paired_replay

## Optional experiment

The internal signature task sometimes returns `(none)` where the original model supplied a list. The optional fallback calls the original model only on an empty prediction, accepting its list only if every entry is a distinct Python identifier in the required output format. It never reads answers, runs the target, or uses the syntax solver. Valid formatting cannot guarantee correctness. A genuinely optional argument can be reintroduced.

The rule was chosen after examining the public data. Across 108 questions and two seeds, the original had 57 correct, the challenger 139 and the fallback 149 of 216. The fallback recovered 12 of 18 lost answers and forfeited two other correct predictions. This replay reused existing responses. Running the strategy lazily would cost 20 extra baseline requests and 1,520 extra recorded tokens. Do not present it as equal-budget, independent, hosted or official evidence.

## Blind evaluation contract

Use the full integration commit SHA and record a frozen selected policy and its provider settings before viewing any blind input. Keep expected answers in an independent scoring process. The normal arm calls the provider with `policy.instructions()`, the question string and stage `inference`. The optional arm uses `backend.paired.predict(chat, policy, question)` with a backend.engine.Policy. Its Decision exposes answer, fallback and calls. Reserve up to two requests per input or skip this arm. Record provider tokens and elapsed time separately. Reuse paired baseline responses with `backend.paired.choose(original, candidate)` if already collected, and disclose the logical cost. Do not invoke search on blind questions.

The hosted worker retains its original budget. It does not enable the optional fallback. Passing integration tests does not promote an experimental policy or prove a gain on new inputs.
