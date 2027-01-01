"""Resolve only the verified primary-account V6 checkout."""

import subprocess
from pathlib import Path

from evaluation_v5 import run as prior

REV = "d1ea2af9858f2b41748470a3869921408918dc43"
POLICY = "28a85be7095c424d10d74f17b0c29de214c2b73759b59d254507a569601ed871"
ROUTER = "61c73d2cdec340952182b7da0a2adc89789e5704cee4df5b86f8ee6c693f4ec1"


def verified_system(rev):
    root = Path(prior.v4.__file__).resolve().parents[1]

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

    if (
        rev != REV
        or git("rev-parse", "HEAD") != REV
        or git("status", "--porcelain", "--untracked-files=no")
    ):
        raise ValueError("Wrong revision or modified engine")
    for path, digest in [
        ("tools/route_v6.py", ROUTER),
        ("docs/evaluation/policy-v6.json", POLICY),
    ]:
        if prior.sha((root / path).read_bytes()) != digest:
            raise ValueError("Frozen source mismatch")
    from tools import route_v6

    for version, module in [(4, prior.v4), (5, prior.v5), (6, route_v6)]:
        if Path(module.__file__).resolve() != root / f"tools/route_v{version}.py":
            raise ValueError("Mixed engine paths")
    prior.check()
    route_v6.verified_policy()
    return route_v6.system
