"""DARWIN workbench. Run python3 workbench.py and open the printed loopback URL.

The real-source task lists required arguments to Python functions or bound
methods in declaration order. It uses installed source, so scores can vary by
Python version. This is a deterministic code tool, not the competition starter.
Only the trusted functions listed below are inspected. Never import user code.
"""
import ast
import time
from datetime import datetime, timezone
import platform
import functools
import inspect
import json
import pathlib
import random
import re
import statistics
import textwrap
import unittest
from http.server import BaseHTTPRequestHandler

import darwin
import evolve

GENES = ("defaults", "bound", "keyword_only")


def predict(inputs, flags):
    """Read syntax only. No evaluation or imports of the input source."""
    tree = ast.parse(inputs["source"])
    args = next(n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))).args
    positional = args.posonlyargs + args.args
    if "defaults" in flags and args.defaults:
        positional = positional[:-len(args.defaults)]
    if "bound" in flags and inputs["bound"]:
        positional = positional[1:]
    if "keyword_only" in flags:
        positional += [a for a, default in zip(args.kwonlyargs, args.kw_defaults) if default is None]
    return ", ".join(a.arg for a in positional) or "(none)"


def source_cases():
    groups = [
        ("DARWIN", [darwin.run, darwin.assess, evolve.evolve, evolve.report,
                    evolve.Checks().test_budget, experiment], False),
        ("text", [textwrap.wrap, textwrap.fill, textwrap.TextWrapper().wrap,
                  re.split, re.sub], False),
        ("statistics", [statistics.mean, statistics.quantiles, statistics.NormalDist().cdf,
                        statistics.NormalDist.from_samples], False),
        ("functools", [functools.lru_cache, functools.update_wrapper, functools.wraps], False),
        ("random", [random.Random().sample, random.Random().randrange,
                    random.Random().uniform, random.Random().choices], True),
        ("pathlib", [pathlib.Path(".").read_text, pathlib.Path(".").write_text,
                     pathlib.Path(".").mkdir], True),
    ]
    for family, functions, reserved in groups:
        for fn in functions:
            params = inspect.signature(fn, follow_wrapped=False).parameters.values()
            expected = ", ".join(p.name for p in params if p.default is inspect.Parameter.empty
                                 and p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)) or "(none)"
            data = dict(source=textwrap.dedent(inspect.getsource(fn)), bound=inspect.ismethod(fn))
            yield evolve.Case(family + "/" + fn.__qualname__, family, data, expected,
                              critical=fn is darwin.run, reserved=reserved)





def experiment(task, *, limit, use_fi=False):
    if task not in ("source", "release") or type(limit) is not int or limit not in (64, 128, 256):
        raise ValueError("Unknown task or budget")
    if type(use_fi) is not bool:
        raise ValueError("Invalid scorer")
    cases, genes, fn = ((CASES, GENES, predict) if task == "source" else
                        (evolve.CASES, evolve.GENES, evolve.predict))
    # Record actual responses, including the independently evaluated reserved pass.
    trace = []
    timings = []
    started = datetime.now(timezone.utc).isoformat()
    clock = time.perf_counter_ns()
    def observe(inputs, flags):
        start = time.perf_counter_ns()
        answer = fn(inputs, flags)
        timings.append((time.perf_counter_ns() - start) / 1e6)
        trace.append(answer)
        return answer
    options = {"score": evolve.fi_equal} if use_fi else {}
    result = evolve.evolve(cases, genes, observe, limit, **options)
    dev = [x for x in cases if not x.reserved]
    reserved = [x for x in cases if x.reserved]
    for row in result["candidates"]:
        i = row["id"] * len(dev)
        row["answers"] = trace[i:i+len(dev)]
        row["predict_ms"] = sum(timings[i:i+len(dev)])
    result.update(started=started, elapsed_ms=(time.perf_counter_ns()-clock)/1e6,
                  python=platform.python_version(), genes=list(genes))
    best = result["candidates"][result["selected"]]
    offset = best["id"] * len(dev)
    end = len(trace) - len(reserved)
    answers = trace[:len(dev)] + trace[end-len(reserved):end]
    chosen = trace[offset:offset+len(dev)] + trace[end:]
    evidence = []
    for case, before, after in zip(dev + reserved, answers, chosen, strict=True):
        evidence.append(dict(name=case.name, expected=case.expected, before=before,
                             after=after, reserved=case.reserved, family=case.family,
                             critical=case.critical, inputs=case.inputs if task == "release" else None))
    result.update(task=task, scorer="Future AGI Equals" if use_fi else "Exact match",
                  evidence=evidence, policy={"task": task, "flags": best["flags"]})
    return result


CASES = tuple(source_cases())


class Tests(unittest.TestCase):
    def test_blind(self):
        for task in ("source", "release"):
            for budget in (64, 128, 256):
                r = experiment(task, limit=budget)
                self.assertLessEqual(r["calls"], budget)
                for split in (True, False):
                    rows = [x for x in r["evidence"] if x["reserved"] == split]
                    for key, index in [("before", 0), ("after", r["selected"])]:
                        hits = sum(x[key] == x["expected"] for x in rows)
                        expected = (r["reserved"]["baseline" if key == "before" else "selected"]
                                    if split else r["candidates"][index]["passed"])
                        self.assertEqual(hits, expected)

    def test_parser(self):
        sample = {"source": "async def f(this, x, /, y=2, *, z, w=None): pass", "bound": True}
        self.assertEqual(predict(sample, GENES), "x, z")

    def test_limits(self):
        for task, cap in [("untrusted", 64), ("source", -1), ("release", True)]:
            with self.assertRaises(ValueError):
                experiment(task, limit=cap)


PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>DARWIN · Experiment desk</title>
<style>
*{box-sizing:border-box}body{margin:auto;background:#101210;color:#f5f4ec;font:15px/1.5 system-ui;max-width:1200px;padding:3vw}
header,form,nav,.stats{display:flex;align-items:center;gap:15px;flex-wrap:wrap}
header{justify-content:space-between;padding-bottom:16px;border-bottom:1px solid #46483e}
small,label,th,button,select,code{font:12px monospace;letter-spacing:.03em}
small,label,p,th{color:#babeb4}h1{font:normal clamp(38px,6vw,78px)/1 Georgia;margin:34px 0 12px}
h1 i,header strong,.good{color:#c2fb7b}.bad{color:#ffb29a}
select,button{padding:12px;border:1px solid #484d42;border-radius:5px;background:#22251f;color:white;cursor:pointer}
select{display:block;margin-top:6px;max-width:100%}form{align-items:end;margin:30px 0}
button:hover,button[aria-pressed=true]{border-color:#c2fb7b}#go{background:#c2fb7b;color:#101210;font-weight:bold}
button:disabled{opacity:.5}article{padding:20px;background:#1c201b;flex:1;min-width:150px}
article strong{display:block;font-size:28px;font-weight:500}.stats{gap:2px;margin:20px 0}
nav{margin:24px 0 12px;gap:6px}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;text-align:left}
th,td{padding:13px 9px;border-bottom:1px solid #353a32}td{font-size:14px}
meter{width:100%;min-width:65px;accent-color:#c2fb7b}#note{overflow-wrap:anywhere}
@media(max-width:550px){body{padding:18px}td{font-size:12px}article{min-width:120px}button{padding:10px}}
</style>
<header><strong>◈ D A R W I N</strong><small>LOCAL LAB / 01</small></header>
<h1>Experiment <i>desk</i></h1>
<p id="intro"></p>
<form id="settings">
<label>Task<select id="task"><option value="source">Python call signatures</option><option value="release">Synthetic release policy</option></select></label>
<label>Prediction limit<select id="limit"><option>64</option><option>128</option><option selected>256</option></select></label>
<label>Scorer<select id="scorer"><option>Exact match</option><option>Future AGI Equals</option></select></label>
<button id="go">Run experiment →</button></form>
<p id="status" role="status"></p>
<main hidden id="output">
<div class="stats" id="stats"></div><p id="note"></p>
<nav><button id="variants">Candidates</button><button id="cases">Case evidence</button>
<button id="save">Export run ↓</button><button id="policy">Export flags ↓</button></nav>
<div class="scroll"><table><thead id="head"></thead><tbody id="rows"></tbody></table></div>
<p>Reserved cases are scored after selection. Treat repeated runs as diagnostics. No official Track 03 data is included.</p>
</main>
<script>
const el=id=>document.getElementById(id)
let run
function reset(){
 el('output').hidden=true
 el('status').textContent=''
 el('intro').textContent=el('task').value==='source'?
 'Find required arguments in real Python source. Compare syntax analysis against runtime signatures.':
 'Check whether a deployment has two independent approvals and passing checks.'
}
reset()
el('settings').onchange=reset
function table(cases){
 el('cases').setAttribute('aria-pressed',cases)
 el('variants').setAttribute('aria-pressed',!cases)
 const fields=cases?['Case','Split','Original','Selected','Expected']:['ID','Flags','Score','Passed','Losses','Decision']
 el('head').innerHTML='<tr>'+fields.map(x=>'<th>'+x+'</th>').join('')+'</tr>'
 el('rows').replaceChildren()
 for(const c of cases?run.evidence:run.candidates){
  const tr=el('rows').insertRow()
  const values=cases?[c.name,c.reserved?'Reserved':'Dev',c.before,c.after,c.expected]:
   ['V'+c.id,c.flags.join(' + ')||'Original',null,c.passed+'/'+run.size,c.losses.length,
    c.id===run.selected?'Selected':c.blockers.length?'Blocked':c.eligible?'Eligible':'Declined']
  values.forEach((v,i)=>{
   const cell=tr.insertCell()
   if(v===null){const m=document.createElement('meter');m.max=run.size;m.value=c.passed;cell.append(m)}
   else cell.textContent=v
   if(cases&&(i===2||i===3))cell.className=v===c.expected?'good':'bad'
   if(!cases&&c.id===run.selected)cell.className='good'
   if(!cases&&c.losses.length&&i===4)cell.textContent=c.losses.join(', ')
  })
 }
}
el('variants').onclick=()=>table(false)
el('cases').onclick=()=>table(true)
function download(data,name){
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
 a.download='darwin-'+run.task+'-'+name+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
el('save').onclick=()=>download(run,'run')
el('policy').onclick=()=>download(run.policy,'policy')
el('settings').onsubmit=async e=>{
 e.preventDefault();reset()
 const data={task:el('task').value,limit:Number(el('limit').value),use_fi:el('scorer').selectedIndex===1}
 for(const item of el('settings').elements)item.disabled=true
 el('status').textContent='Evaluating candidates…'
 try{
  const response=await fetch('/run',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
  const result=await response.json()
  if(!response.ok)throw Error(result.error)
  run=result
  const r=run.reserved,best=run.candidates[run.selected]
  el('status').textContent=run.scorer+' · '+run.candidates.length+' candidate configurations'
  el('stats').replaceChildren()
  for(const [name,value] of [['Development',run.candidates[0].passed+' → '+best.passed+' / '+run.size],
   ['Reserved',r.baseline+' → '+r.selected+' / '+r.size],['Calls',run.calls+' / '+run.budget],['Selected','V'+run.selected]]){
   const box=document.createElement('article')
   box.innerHTML='<small>'+name+'</small><strong>'+value+'</strong>';el('stats').append(box)
  }
  el('note').textContent='Development cases lost if removed · '+(Object.entries(run.rollback).map(([k,v])=>k+' '+(v??'untested')).join(' / ')||'No flags selected')
  table(false);el('output').hidden=false
 }catch(error){el('status').textContent=error.message}
 finally{for(const item of el('settings').elements)item.disabled=false}
}
</script></html>"""


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, value, mime="application/json"):
        data = (value if mime == "text/html" else json.dumps(value)).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        page = pathlib.Path(__file__).with_name("DARWIN.html")
        if self.path == "/" and page.is_file():
            return self.reply(200, page.read_text(encoding="utf-8"), "text/html")
        if self.path not in ("/", "/classic"):
            return self.reply(404, {"error": "Unknown route"})
        self.reply(200, PAGE, "text/html")

    def do_POST(self):
        host = "127.0.0.1:" + str(self.server.server_port)
        if (self.path != "/run" or self.headers.get("Host") != host or
                self.headers.get("Origin") != "http://" + host or
                self.headers.get_content_type() != "application/json"):
            return self.reply(403, {"error": "Local requests only"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 512:
                raise ValueError
            data = json.loads(self.rfile.read(size))
            result = experiment(**data)
        except (TypeError, ValueError):
            return self.reply(400, {"error": "Invalid experiment settings"})
        except ImportError:
            return self.reply(503, {"error": "Install agent-learning-kit==0.3.9 in this environment or select Exact match."})
        except Exception:
            return self.reply(500, {"error": "Evaluation failed. Check the local scorer installation."})
        self.reply(200, result)


if __name__ == "__main__":
    from http.server import ThreadingHTTPServer
    with ThreadingHTTPServer(("127.0.0.1", 8765), Handler) as server:
        print("DARWIN running at http://127.0.0.1:8765", flush=True)
        server.serve_forever()
