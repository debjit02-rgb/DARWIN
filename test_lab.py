"""Exercise the actual HTTP handler in memory, including its origin checks."""
from io import BytesIO
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import build
import evolve
import workbench


class Connection:
    def __init__(self, data):
        self.data = BytesIO(data)
        self.output = BytesIO()

    def makefile(self, *args):
        return self.data

    def sendall(self, data):
        self.output.write(data)


def request(path, data=None, origin="http://127.0.0.1:8765", mime="application/json"):
    payload = json.dumps(data).encode() if data is not None else b""
    method = "POST" if data is not None else "GET"
    conn = Connection((f"{method} {path} HTTP/1.0\r\nHost: 127.0.0.1:8765\r\n"
                       f"Origin: {origin}\r\nContent-Type: {mime}\r\n"
                       f"Content-Length: {len(payload)}\r\n\r\n").encode() + payload)
    with patch.object(workbench.Handler, 'log_message'):
        workbench.Handler(conn, ("127.0.0.1", 8000), SimpleNamespace(server_port=8765))
    header, body = conn.output.getvalue().split(b"\r\n\r\n")
    return int(header.split()[1]), body.decode()


class WebTests(unittest.TestCase):
    def test_allowed_pages(self):
        self.assertIn('id="recordings"', request('/')[1])
        self.assertIn('Experiment desk', request('/classic')[1])
        for path in ('/.env', '/workbench.py', '/../README.md'):
            self.assertEqual(request(path)[0], 404)

    def test_input_boundary(self):
        good = dict(task='source', limit=64)
        self.assertEqual(request('/run', good, origin="https://example.com")[0], 403)
        self.assertEqual(request('/run', good, mime="text/plain")[0], 403)
        self.assertEqual(request('/run', dict(good, adapter='custom'))[0], 400)
        self.assertEqual(request('/run', {"task": "x" * 512})[0], 400)
        self.assertEqual(request('/run', dict(good, limit=32))[0], 400)

    def test_scorer_error(self):
        for exception, expected in ((ImportError, 503), (RuntimeError, 500)):
            with patch.object(evolve, 'fi_equal', side_effect=exception('private detail')):
                status, body = request('/run', dict(task='release', limit=64, use_fi=True))
                self.assertEqual(status, expected)
                self.assertNotIn('private detail', body)

    def test_evidence_all_runs(self):
        for task in ('release', 'source'):
            for n in (64, 128, 256):
                status, body = request('/run', dict(task=task, limit=n))
                self.assertEqual(status, 200)
                r = json.loads(body)
                self.assertNotIn('"source":', body)
                self.assertLessEqual(r["calls"], n)
                cases = [e for e in r['evidence'] if not e['reserved']]
                for c in r['candidates']:
                    self.assertEqual(len(c['answers']), len(cases))
                    self.assertEqual(c['passed'], sum(a == e['expected']
                                     for a, e in zip(c['answers'], cases, strict=True)))
                    self.assertGreaterEqual(c['predict_ms'], 0)
                    if c['parent'] is not None:
                        flags = r['candidates'][c['parent']]['flags']
                        self.assertEqual(len(set(c['flags']) - set(flags)), 1)

    def test_bundle(self):
        page = Path(build.ROOT / 'DARWIN.html').read_text()
        self.assertNotIn('src="/assets/', page)
        data = json.loads(page.split('id="recordings">')[1].split('</script>')[0])
        self.assertEqual(len(data['runs']), 6)
        self.assertEqual(data['demo']['selected'], 'distinct_and_green')
        for r in data['runs']:
            self.assertTrue(r['candidates'][r['selected']]['eligible'])
            self.assertTrue(r['calls'] <= r['budget'])


if __name__ == '__main__':
    unittest.main()
