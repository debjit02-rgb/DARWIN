"""Small public prompt diagnostic, never part of the blind suite."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from backend.provider import signature_text, signature_prompt
from backend.engine import decode

GUIDANCE = "List mandatory names in order. A bare * does not make later parameters optional."
CASES = [
    ("bound method", "paint(self, wall)", "wall"),
    ("function", "paint(self, wall)", "self, wall"),
    ("bound method", "trace(owner, /, event, *, tag=None)", "event"),
    ("function", "trace(owner, /, event, *, tag=None)", "owner, event"),
    ("bound method", "stamp(cls, *, code)", "code"),
    ("bound method", "stamp(cls, *, code=None)", "(none)"),
    ("bound method", "close(self)", "(none)"),
    ("function", "close(self)", "self"),
]


def run(path):
    cfg = json.loads(Path("docs/evaluation/qwen-candidate.json").read_text())
    with open(path, "rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest() != cfg["gguf_sha256"]:
            raise ValueError("Wrong model")
    prompts = [cfg["candidate"]["typed_system"], signature_prompt(decode(json.dumps(dict(guidance=GUIDANCE))).instructions())]
    proc = subprocess.Popen(["node","tools/cpu.mjs",path,"typed"], text=True,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for index,(mode, signature, target) in enumerate(CASES):
            question = f"Callable type: {mode}\nSignature: {signature}"
            outputs = [None, None]
            for i in ([1,0] if index%2 else [0,1]):
                print(json.dumps([prompts[i], question, "inference", 42, 0]),file=proc.stdin,flush=True)
                line = next(l for l in proc.stdout if l.startswith("OUTPUT:"))
                outputs[i] = signature_text(json.loads(line[7:]))
            print(json.dumps(dict(question=question,expected=target,previous=outputs[0],
                                  revised=outputs[1])), flush=True)
    finally:
        proc.stdin.close()
        proc.wait(timeout=20)


if __name__ == "__main__":
    run(sys.argv[1])
