# Private worker release decisions

The worker freezes the development winner before reading reserved cases. It keeps selected, candidate evidence and historical measurements unchanged. On completion it writes release in the same transaction as case memory. The policy endpoint returns the effective policy and release_action. A veto returns policy zero (the original baseline for this run), and agent.zip remains blocked. Legacy detail requests compute this decision in memory. This cannot recall an already downloaded agent or switch a deployed model.

In addition to existing vetoes, require a positive paired net gain after removing any single reserved family. Pair on unique case keys, check family membership and reconcile counts and losses. Missing support, a tie, or a win confined to one family is insufficient. This is a sensitivity test, not a statistical confidence interval. Related examples can still share errors. A tiny suite may have no path to acceptance. Probe-only wins remain useful in research but cannot authorize release on their own. No runner-up is tried on held-out data.

Run python3 manage.py test tests with PostgreSQL. Before merging, independently check isolated-family gains, cross-family gains, a net gain with a loss, tied scores, memory recurrence, missing pairs, legacy exports and unchanged inference counts. Keep official scoring separate.
