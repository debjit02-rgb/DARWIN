"""Offline adapter for externally scored paired outcomes. No implicit official status."""

import json
from hashlib import sha256
from pathlib import Path


def import_pairs(reference, candidate):
    """Join normalized judge outputs without sending answers to a proposal model."""

    def read(path):
        if Path(path).stat().st_size > 4_000_000:
            raise ValueError("Report too large")
        raw = Path(path).read_bytes()
        records = {}
        for line in raw.splitlines():
            item = json.loads(line)
            if (
                not isinstance(item, dict)
                or set(item) != {"id", "family", "passed", "critical"}
                or any(
                    type(item[k]) is not str or not 1 <= len(item[k].strip()) <= 200
                    for k in ["id", "family"]
                )
                or any(type(item[k]) is not bool for k in ["passed", "critical"])
                or item["id"] in records
            ):
                raise ValueError("Invalid or duplicate result")
            records[item["id"]] = item
        return records, sha256(raw).hexdigest()

    a, bid = read(reference)
    b, cid = read(candidate)
    if (
        not a
        or a.keys() != b.keys()
        or any(a[k][f] != b[k][f] for k in a for f in ("family", "critical"))
    ):
        raise ValueError("Unpaired results")
    before = {k for k in a if a[k]["passed"]}
    after = {k for k in b if b[k]["passed"]}
    return dict(
        source="external, unverified",
        official=False,
        reference_hash=bid,
        candidate_hash=cid,
        total=len(a),
        baseline=len(before),
        candidate=len(after),
        wins=sorted(after - before),
        losses=sorted(before - after),
        critical=sorted(k for k in before - after if a[k]["critical"]),
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference")
    parser.add_argument("candidate")
    args = parser.parse_args()
    print(json.dumps(import_pairs(args.reference, args.candidate), indent=2))
