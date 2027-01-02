"""Create portable inference archives without any development examples or labels."""
import io
import json
import zipfile
from pathlib import Path

from .engine import Policy
from .release import checks, decide
from .export_review import review


def manifest(run):
    result = run.result
    release = review(result, run.config)
    chosen = release["effective"]
    policy = result["candidates"][chosen]["policy"] if chosen else vars(Policy())
    return dict(model=run.config["model"], policy=policy,
                system=Policy(**policy).instructions(),
                suite_hash=result.get("suite_hash"), source_run=str(run.pk),
                release_action=release["action"])


def blockers(result):
    # Raw research audits expose diagnostic gates, not a release authorization.
    if "release" in result:
        return decide(result)["reasons"]
    return checks(result)


RUNNER = '''"""Run a single task with the exported policy. Requires its configured model provider."""
import argparse
import json
from pathlib import Path
from provider import Ollama
from cloud import FreeModel, GEMINI

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("question", help="Callable type and Python signature")
    args = parser.parse_args()
    policy = json.loads(Path(__file__).with_name("policy.json").read_text(encoding="utf-8"))
    chat = (FreeModel if policy["model"] == GEMINI else Ollama)(policy["model"])
    print(chat(policy["system"], args.question, "inference"))

if __name__ == "__main__":
    main()
'''


def archive(run):
    if review(run.result, run.config)["reasons"]:
        raise ValueError("Release checks failed")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("policy.json", json.dumps(manifest(run), indent=2))
        z.writestr("agent.py", RUNNER)
        z.write(Path(__file__).with_name("provider.py"), "provider.py")
        z.write(Path(__file__).with_name("cloud.py"), "cloud.py")
        z.writestr("README.txt", "Python 3.12. Use Ollama locally or supply GEMINI_API_KEY from a billing-disabled project and DARWIN_GEMINI_FREE_TIER=confirmed for Gemini.\n"
                   "Run python3 agent.py 'Callable type: function\nSignature: send(to, count=1)'\n"
                   "Local Python signature exercise. No official challenge compatibility implied.\n")
    return buffer.getvalue()
