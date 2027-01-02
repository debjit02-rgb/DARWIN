"""Exercise a freshly extracted agent via HTTP without a model or framework."""
from http.server import HTTPServer, BaseHTTPRequestHandler
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
from types import SimpleNamespace
from unittest import TestCase
import zipfile

from backend.bundle import archive


class StandIn(BaseHTTPRequestHandler):
    def do_POST(self):
        self.server.payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"done": True, "message": {"content": "destination"}}).encode())

    def log_message(self, *args):
        pass


class PortableTests(TestCase):
    def test_independent_runner(self):
        from backend.audit import run_audit
        from backend.suite import signature_suite
        from tests.test_audit import oracle

        def chat(system, prompt, stage):
            if stage == "proposal":
                return '{"guidance":"Verify inputs","verify":true}'
            return oracle(prompt) if "Verify inputs" in system else "wrong"

        run = SimpleNamespace(pk="test-run", config={"model":"qwen3:8b"},
                              result=run_audit(signature_suite(), chat, rounds=1, pairs=1))
        with HTTPServer(("127.0.0.1",0),StandIn) as server, TemporaryDirectory() as folder:
            with zipfile.ZipFile(io.BytesIO(archive(run))) as z:
                z.extractall(folder)
            # Redirect only the test copy to a disposable port. No production service required.
            provider=Path(folder)/"provider.py"
            provider.write_text(provider.read_text().replace(":11434/",f":{server.server_port}/"))
            thread=threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                env={k:v for k,v in os.environ.items() if k != "PYTHONPATH"}
                result=subprocess.run([sys.executable,"-S","agent.py","Signature: send(destination)"],
                                      cwd=folder,env=env,timeout=10,capture_output=True,text=True,check=True)
                self.assertEqual(result.stdout.strip(),"destination")
                self.assertIn("Verify inputs",server.payload["messages"][0]["content"])
            finally:
                server.shutdown()
                thread.join()
