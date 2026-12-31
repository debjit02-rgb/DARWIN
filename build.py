"""Package the Vite output with measurements from the installed Python runtime."""
import json
from pathlib import Path
import re
import subprocess
import sys
from dataclasses import asdict

import darwin
import workbench

ROOT = Path(__file__).resolve().parent
UI = ROOT / "ui"


def recordings():
    demo = darwin.experiment()
    demo["cases"] = [asdict(c) for c in darwin.CASES]
    demo["answers"] = {key: darwin.run(fn) for key, fn in darwin.POLICIES.items()}
    return {"demo": demo, "runs": [workbench.experiment(task, limit=n)
                                    for task in ("release", "source")
                                    for n in (256, 128, 64)]}


def package():
    dist = UI / "dist"
    html = (dist / "index.html").read_text()
    script, = re.findall(r'<script type="module"[^>]*src="/([^"]+)"></script>', html)
    style, = re.findall(r'<link rel="stylesheet"[^>]*href="/([^"]+)">', html)
    js = (dist / script).read_text().replace("</script", r"<\/script")
    css = (dist / style).read_text()
    html = re.sub(r'<script type="module"[^>]*></script>', '', html)
    html = re.sub(r'<link rel="stylesheet"[^>]*>', lambda _: f'<style>{css}</style>', html)
    payload = json.dumps(recordings(), separators=(",", ":")).replace("<", r"\u003c")
    html = html.replace('id="recordings">{}</script>', f'id="recordings">{payload}</script>')
    licenses = '\n'.join(p.read_text() for p in sorted((UI / "src/fonts").glob("*.txt")))
    for name in ("react", "react-dom", "scheduler"):
        licenses += (UI / "node_modules" / name / "LICENSE").read_text()
    html = html.replace('</body>', f'<script type="module">{js}</script></body>')
    (ROOT / 'DARWIN.html').write_text(html + '\n<!--\n' + licenses + '\n-->')
    print("Built DARWIN.html with six exact-match runs and the seven-case demo.")


if __name__ == '__main__':
    if '--package-only' not in sys.argv:
        subprocess.run(['npm', 'run', 'build'], cwd=UI, check=True)
    package()
