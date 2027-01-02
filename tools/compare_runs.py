"""Compare already-scored paired reports. Never run organizer code or publish IDs."""
import argparse
import json
from pathlib import Path

from backend.intake import digest, validate
from tools.pin_starter import fingerprint


def compare(folder, expected):
    manifest = Path(folder) / "manifest.json"
    if fingerprint(folder) != expected:
        raise ValueError("Input fingerprint mismatch")
    before = digest(manifest)
    report = validate(folder)
    if before != report["manifest_sha256"] or fingerprint(folder) != expected:
        raise ValueError("Inputs changed during evaluation")
    reasons = []
    if report["losses"]:
        reasons.append("previously passing cases lost")
    if report["delta"] <= 0:
        reasons.append("no net gain")
    return dict(
        schema=1, official=False, input_pin=expected, manifest_sha256=before,
        baseline_sha256=report["reference_hash"], candidate_sha256=report["candidate_hash"],
        total=report["total"], baseline=report["baseline"], candidate=report["candidate"],
        delta=report["delta"], fixes=len(report["wins"]), losses=len(report["losses"]),
        critical_losses=len(report["critical"]), reasons=reasons,
        decision="block" if reasons else "review",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder")
    parser.add_argument("--expect", required=True)
    args = parser.parse_args()
    try:
        report = compare(args.folder, args.expect)
    except (OSError, LookupError, TypeError, ValueError, RecursionError):
        parser.error("Invalid inputs. Check the pin, manifest, permissions and paired rows.")
    print(json.dumps(report, sort_keys=True))
    return int(report["decision"] == "block")


if __name__ == "__main__":
    raise SystemExit(main())
