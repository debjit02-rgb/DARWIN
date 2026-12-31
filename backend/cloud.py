"""Optional hosted transport. Only fixed, explicitly free models are accepted."""
import json
import os
import re
import time
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def configured_model():
    model = os.environ.get("DARWIN_FREE_MODEL", "")
    if os.environ.get("OPENROUTER_API_KEY") and re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+:free", model):
        return model
    return None


class FreeModel:
    def __init__(self, model):
        if not model or configured_model() != model:
            raise ValueError("Hosted model unavailable")
        self.model = model
        self.tokens = {"input": 0, "output": 0}
        self.next_request = 0.0

    def __call__(self, system, prompt, stage):
        proposing = stage == "proposal"
        data = {"model": self.model, "messages": [{"role":"system","content":system},
                {"role":"user","content":prompt}], "temperature": 0.65 if proposing else 0,
                "max_tokens": 350 if proposing else 100, "stream":False}
        wait = self.next_request - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        self.next_request = time.monotonic() + 3.2
        request = Request("https://openrouter.ai/api/v1/chat/completions",
                          data=json.dumps(data).encode(), headers={
                              "Content-Type":"application/json",
                              "Authorization":"Bearer "+os.environ["OPENROUTER_API_KEY"]})
        with build_opener(NoRedirect()).open(request, timeout=90) as response:
            result = json.load(response)
        choice = result["choices"][0]
        if choice.get("finish_reason") != "stop":
            raise ValueError("Incomplete generation")
        usage = result.get("usage") or {}
        self.tokens["input"] += usage.get("prompt_tokens") or 0
        self.tokens["output"] += usage.get("completion_tokens") or 0
        return choice["message"]["content"]
