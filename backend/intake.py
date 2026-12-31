"""Pin organizer files and validate paired reports offline. No execution or upload."""
import argparse
import hashlib
import json
from pathlib import Path
from .benchmark import import_pairs


def digest(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def validate(folder):
    root=Path(folder).resolve(strict=True)
    manifest=json.loads((root/"manifest.json").read_text())
    if not isinstance(manifest,dict) or not all(isinstance(manifest.get(k),str) and manifest[k].strip()
                                               for k in ("source","revision")):
        raise ValueError("Document origin and revision")
    allow=manifest.get("allowed")
    if not isinstance(allow,list) or not allow or not all(isinstance(k,str) and k.strip() for k in allow):
        raise ValueError("No confirmed mutation allowlist")
    files={}
    for role in ("starter","practice","harness","rules","baseline_config","candidate_config",
                 "baseline_results","candidate_results"):
        entry=manifest["artifacts"][role]
        path=(root/entry["file"]).resolve(strict=True)
        if not path.is_relative_to(root) or not path.is_file() or not path.stat().st_size or digest(path)!=entry["sha256"]:
            raise ValueError("Invalid or changed artifact: "+role)
        files[role]=path
    if len(set(files.values()))!=len(files):
        raise ValueError("Each artifact needs its own file")
    def config(role):
        obj=json.loads(files[role].read_text())
        if not isinstance(obj,dict): raise ValueError("Expected a configuration object")
        return obj
    a,b=config("baseline_config"),config("candidate_config")
    changed=sorted(k for k in a.keys()|b.keys() if k not in a or k not in b or
                   json.dumps(a[k],sort_keys=True)!=json.dumps(b[k],sort_keys=True))
    if not changed or set(changed)-set(allow):
        raise ValueError("Missing or unapproved top-level changes")
    report=import_pairs(files["baseline_results"],files["candidate_results"])
    report.update(revision=manifest["revision"],manifest_sha256=digest(root/"manifest.json"),
                  changed=changed,delta=report["candidate"]-report["baseline"])
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder")
    print(json.dumps(validate(parser.parse_args().folder),indent=2))
