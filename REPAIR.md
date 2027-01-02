# Automatic regression repair

Opt in on the private Django worker with a JSON POST to /api/runs.

```json
{"repair":true,"rounds":2,"pairs":1,"budget":74,"scorer":"exact"}
```

A regression against the leading parent uses the next available proposal slot for one targeted repair. The prompt includes the rejected settings, up to four development failures classified by error and up to three example inputs to preserve. It does not supply reserved rows or use reserved feedback. Partial adaptive runs contribute only observed outcomes. Candidate scoring protects all incumbent successes and all observed additional gains, even those omitted from the prompt. Invalid or duplicate proposals consume their slot. A failed repair cannot recursively trigger another repair. Independent subsequent ordinary proposals may still trigger a new repair.

The repair competes under the existing ranking, probe and release rules. Only complete eligible rows can win. The scheduler reserves the normal full evaluation cost before attempting the next round. No extra calls beyond the run cap. A repair displaces exploration and can worsen the final score. Leave it disabled by default.

Inspect result.repair.attempts for the parent, observed losses and gains, rejected policy and outcome. An eligible outcome does not imply release. A deferred reason indicates a pending repair ran out of rounds or budget. Compare release.effective with selected before using a policy.

## Validation

Run python3 manage.py test tests.test_repair with a disposable PostgreSQL database. These are simulated control-flow tests. The worker fixture deliberately breaks reserved predictions after a development repair to verify rollback. The release-v2 runtime lock is preserved. The new active research lock is evaluation/runtime-repair-v3.json.

Two exploratory local CPU checks used the public signature suite at indices 0, 1, 3, 4, 5, 18 and 22, tools/cpu.mjs and Qwen3 0.6B (seed 11). A scripted bad proposal with model predictions produced no baseline successes, so no repair was triggered. In a second check, scripted baseline and challenger outputs created one lost answer and one gain. The model generated the repair and all five repair predictions. It scored 0/5 and was rejected. These checks demonstrate no accuracy gain. No private or official benchmark was used.

Next compare repair on and off using identical budgets and public inputs with the pinned 7B model. Record trigger frequency, retained gains, losses, costs and final decisions separately. Do not tune on the reserved split.
