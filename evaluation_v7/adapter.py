"""Verify the separate frozen engine checkout before resolving its routers."""

import subprocess
from pathlib import Path

from evaluation_v5 import run as prior

V7 = "207e80bdab51e79892a43a6ddf95903948fe4eab"
ROUTER = "450172a5c94a10bf78283ec4a684e69a560e3ea9edf6d54dcad92fd7f1121af8"
POLICY = "34bba6b6d2107403048d48701ecb6f6c863621cd7a80b8c4d2182148027d9402"


def verified():
    root = Path(prior.v4.__file__).resolve().parents[1]

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

    if git("rev-parse", "HEAD") != V7 or git("status", "--porcelain"):
        raise ValueError("Expected clean frozen engine")
    for path, digest in [
        ("tools/route_v7.py", ROUTER),
        ("docs/evaluation/policy-v7.json", POLICY),
    ]:
        if prior.sha((root / path).read_bytes()) != digest:
            raise ValueError("Frozen hash mismatch")
    prior.check()
    from tools import route_v7

    for n, module in [(4, prior.v4), (5, prior.v5), (7, route_v7)]:
        if Path(module.__file__).resolve() != root / f"tools/route_v{n}.py":
            raise ValueError("Mixed routers")
    route_v7.verified_policy()
    return route_v7.system
