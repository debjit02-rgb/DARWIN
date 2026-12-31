"""Ollama only. No automatic model download, network fallback or remote URLs."""
import json
from urllib.request import Request, ProxyHandler, build_opener

MODELS = ("qwen3:8b", "qwen2.5:7b-instruct", "qwen3:0.6b")
BASE = "http://127.0.0.1:11434/api/"


def request(route, payload=None, timeout=120):
    body = json.dumps(payload).encode() if payload is not None else None
    req = Request(BASE + route, data=body, headers={"Content-Type": "application/json"})
    with build_opener(ProxyHandler({})).open(req, timeout=timeout) as response:
        return json.load(response)


def available():
    return [m["name"] for m in request("tags", timeout=3)["models"] if m["name"] in MODELS]


class Ollama:
    def __init__(self, model):
        if model not in MODELS:
            raise ValueError("Unsupported model")
        self.model = model
        self.tokens = {"input": 0, "output": 0}

    def __call__(self, system, prompt, stage):
        proposing = stage == "proposal"
        data = dict(model=self.model, stream=False, messages=[
            {"role": "system", "content": system}, {"role": "user", "content": prompt}],
            options=dict(temperature=0.65 if proposing else 0, num_ctx=4096,
                         num_predict=350 if proposing else 100))
        if self.model.startswith("qwen3:"):
            data["think"] = False
        structured = self.model == "qwen3:0.6b" and not proposing
        if structured:
            data["format"] = SIGNATURE_SCHEMA
            data["messages"][0]["content"] = signature_prompt(system)
        if proposing:
            data["format"] = "json"
        out = request("chat", data)
        if not out.get("done") or out.get("done_reason") == "length":
            raise ValueError("Incomplete model response")
        self.tokens["input"] += out.get("prompt_eval_count", 0)
        self.tokens["output"] += out.get("eval_count", 0)
        raw = out["message"]["content"]
        return signature_text(raw) if structured else raw


SIGNATURE_SCHEMA = {
    "type": "object",
    "properties": {"names": {"type": "array", "items": {"type": "string"}}},
    "required": ["names"], "additionalProperties": False,
}


def signature_prompt(instructions):
    return instructions.split("Output comma-separated names")[0].rstrip() + (
        " Exclude parameters with defaults, *args, **kwargs and bound receivers."
        ' Respond as JSON {"names": ["parameter"]}. Use an empty list for zero arguments.')


def signature_text(raw):
    """Validate the model response without consulting any case labels."""
    import keyword
    try:
        obj = json.loads(raw)
    except ValueError:
        return "[invalid response]"
    if not isinstance(obj, dict) or set(obj) != {"names"} or type(obj["names"]) is not list:
        return "[invalid response]"
    names = obj["names"]
    if any(type(n) is not str or not n.isidentifier() or keyword.iskeyword(n) for n in names):
        return "[invalid response]"
    if len(set(names)) != len(names):
        return "[invalid response]"
    return ", ".join(names) or "(none)"
