"""Public bound-method development screen only."""

from evaluation_v3.run import call, identity
from tools.route_v4 import BOUND, manifest

CASES = [
    ("store(self, id, /, *values, group, flags=None)", "id, group"),
    ("load(obj, encoding=None, *, path)", "path"),
    ("pop(this, *, limit=2)", "(none)"),
    ("copy(self, *args, **kw)", "(none)"),
    ("plan(ctx, source, dest=None, *, user, mode, verify=True)", "source, user, mode"),
    ("cast(cls, a: str, b: int = 3)", "a"),
    ("write(receiver, value, *, x=None, y)", "value, y"),
    ("poll(self, timeout=None, *args, callback, **opts)", "callback"),
    ("map(owner, key, value)", "key, value"),
    ("drop(me, /, *, force=False, token: str)", "token"),
    ("flush(self)", "(none)"),
    ("batch(s, *items, size, limit=None, offset)", "size, offset"),
    ("join(self, data=(1, 2), *, output_file)", "output_file"),
    ("decode(client, /, blob, version=1, **opts)", "blob"),
    ("seek(ref, pos, /, step=-1, *, start_at=None)", "pos"),
    (
        "send(instance, channel, *parts, urgent, trace_id, **opts)",
        "channel, urgent, trace_id",
    ),
]
RULES = """Bound method. Delete the first parameter regardless of its name. Ignore /, *, *args, **kwargs and every parameter with a default (=). List ALL remaining names in order, including required keyword-only names after * or *args. Ignore type annotations. Output only names joined by comma and space, or (none) if empty."""
EXAMPLES = """
f(obj, a, b=None, *, c, d=0) -> a, c
g(self, *xs, key, **kw) -> key
h(ctx, x=1) -> (none)"""

DIRECT = """Extract required Python arguments. This is a bound method: always skip the first argument. Skip arguments with '=', *args and **kwargs. Include required names after * or *args. Reply with names only, separated by ', '. Empty list: (none).
Signature: run(self, file, limit=10, *, label, color=None)
file, label
Signature: log(obj, *args, tag, **kw)
tag
Signature: reset(this, hard=False)
(none)"""
SHORT = (
    """Ignore the first parameter (bound receiver), parameters with defaults, *args and **kwargs. Include required keyword-only parameters after * or *args. """
    + manifest()["control"]
)

if __name__ == "__main__":
    print(identity())
    for p in [
        manifest()["candidate"],
        RULES,
        RULES + EXAMPLES,
        DIRECT,
        SHORT,
        SHORT + EXAMPLES,
    ]:
        rows = [call(p, BOUND + q) for q, _ in CASES]
        print(
            sum(
                not r["failure"] and r["answer"] == a for r, (_, a) in zip(rows, CASES)
            ),
            sum(r["input"] + r["output"] for r in rows),
            sum(r["failure"] for r in rows),
            flush=True,
        )
