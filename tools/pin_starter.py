"""Fingerprint Track 03 inputs before inference. No execution, network or writes."""
import argparse
import hashlib
import json
from pathlib import Path

ROLES = ("starter", "practice", "harness", "rules")


def fingerprint(folder):
    root = Path(folder).resolve(strict=True)
    manifest = root / "manifest.json"
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError("invalid manifest")
    data = json.loads(manifest.read_bytes())
    pinned = {key: data[key] for key in ("source", "revision")}
    if not all(isinstance(v, str) and v.strip() for v in pinned.values()):
        raise ValueError("missing provenance")
    pinned["artifacts"] = {}
    seen = [manifest]
    for role in ROLES:
        entry = data["artifacts"][role]
        name = Path(entry["file"])
        if name.is_absolute() or ".." in name.parts:
            raise ValueError("invalid path for " + role)
        path = root
        for part in name.parts:
            path /= part
            if path.is_symlink():
                raise ValueError("linked input for " + role)
        if not path.is_file() or not path.stat().st_size or any(path.samefile(p) for p in seen):
            raise ValueError("missing, empty or duplicate input for " + role)
        seen.append(path)
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != entry["sha256"]:
            raise ValueError("checksum mismatch for " + role)
        pinned["artifacts"][role] = dict(file=str(name), sha256=digest)
    return hashlib.sha256(json.dumps(pinned, sort_keys=True).encode()).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder")
    parser.add_argument("--expect", help="previous input fingerprint")
    args = parser.parse_args()
    try:
        result = fingerprint(args.folder)
    except (OSError, LookupError, TypeError, ValueError):
        raise SystemExit("Invalid starter inputs. Check provenance, files and SHA-256 values.")
    if args.expect is not None and args.expect != result:
        raise SystemExit("Starter fingerprint changed.")
    print(result)
