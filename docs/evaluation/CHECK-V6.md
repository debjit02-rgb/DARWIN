# Check a V6 aggregate offline

Use a separate checkout of `engine/v6-report-check`. Keep the evaluation
checkout pointed at the frozen V6 revision. This command reads only a published
aggregate in the format returned by the evaluation-v6 scorer at `2b5b4e4`.

```sh
python -B -m unittest tools.test_check_v6_report
python -B -m tools.check_v6_report /path/to/results.json
```

Exit 0 means the reported counts support the zero-loss gate. Exit 1 means the
counts support a veto. Exit 2 means the file is missing or inconsistent. A
veto is expected if any comparison loses a case, changes ordinary correctness,
or has no bound-method gain. Raw output drift alone is a warning.

The check covers the declared model, settings, runtime, engine revision,
commitment, 192 calls per arm, paired counts, split totals, derived rates and
agreement between all three comparisons. It cannot authenticate a report,
verify the contents of a private ledger, reproduce confidence intervals, or
authorize a release. The custodian must still recount and replay the ledger.
