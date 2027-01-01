"""One JSON request per process. Local inference only, no training or labels."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from backend.contracts import compare
from backend.provider import request, SIGNATURE_SCHEMA, signature_text
from study import policy

ROOT = Path(__file__).resolve().parent


def predict(data, gguf=None):
    task = data["task"]
    fields = {"arm", "task", "seed"}
    fields |= {"question"} if task == "signature" else {"old","new","caller","symbol"}
    if set(data) != fields or data["arm"] not in ("control", "candidate") or type(data["seed"]) is not int:
        raise ValueError("Invalid input")
    if task == "binding":
        results = compare(data["old"], data["new"], {"caller":data["caller"]}, data["symbol"])
        return dict(answer=results[0]["status"] if len(results)==1 else "unknown",
                    requests=0, input_tokens=0, output_tokens=0)
    if task != "signature" or not isinstance(data["question"], str) or not data["question"].strip():
        raise ValueError("Expected signature")
    if gguf:
        cfg = json.loads((ROOT/"docs/evaluation/qwen-candidate.json").read_text())
        with open(gguf,"rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        if digest != cfg["gguf_sha256"] or data["seed"] != cfg["inference"]["seed"]:
            raise ValueError("Wrong diagnostic weights or seed")
        arm = "baseline" if data["arm"]=="control" else "candidate"
        result = subprocess.run(["node",str(ROOT/"tools/diagnostic.mjs"),str(Path(gguf).resolve())],
            input=json.dumps([cfg[arm]["typed_system"],data["question"],cfg["inference"]]),
            check=True, capture_output=True, timeout=110, text=True)
        output = json.loads(result.stdout)
        answer = signature_text(output["raw"])
        cap, context = 42, 2048
    else:
        lock = json.loads((ROOT/"evaluation/frozen.json").read_text())
        seed = data["seed"]
        name = "control" if data["arm"]=="control" else "darwin"
        trials = [t for t in lock["trials"] if t["seed"]==seed and t["arm"]==name]
        if len(trials)!=1:
            raise ValueError("Unpinned trial")
        genes = trials[0]["genes"]
        model, digest = lock["model"], lock["digest"]
        installed = [m for m in request("tags",timeout=4)["models"] if m["name"]==model]
        if len(installed)!=1 or installed[0]["digest"]!=digest or installed[0].get("remote_host"):
            raise ValueError("Local frozen model unavailable")
        cap, context = 100, 4096
        system = policy(genes).instructions()
        body = dict(model=model,stream=False,options=dict(num_ctx=context,num_predict=cap,temperature=0,seed=seed))
        if "schema" in genes:
            body["format"] = SIGNATURE_SCHEMA
            system = system.split("Output comma-separated names")[0].strip() + (
                " Respond with a JSON object containing the names array. For no required arguments use an empty array.")
        body["messages"] = [dict(role="system",content=system),dict(role="user",content=data["question"])]
        output = request("chat",body,timeout=110)
        if not output.get("done") or output.get("done_reason")=="length" or output.get("model")!=model:
            raise ValueError("Incomplete or mismatched model response")
        raw = output["message"]["content"].strip()
        answer = signature_text(raw) if "schema" in genes else raw
    i,o = output["prompt_eval_count"],output["eval_count"]
    if type(i)!=int or type(o)!=int or not (0<i<=context and 0<o<=cap):
        raise ValueError("Invalid token counts")
    return dict(answer=answer,requests=1,input_tokens=i,output_tokens=o,parser=False,model_digest=digest)


if __name__=="__main__":
    if len(sys.argv)!=1 and (len(sys.argv)!=3 or sys.argv[1]!="--gguf"):
        raise SystemExit("Optional --gguf PATH selects the separate seed-42 diagnostic")
    print(json.dumps(predict(json.load(sys.stdin),sys.argv[2] if len(sys.argv)==3 else None)))
