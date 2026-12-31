"""Exploratory reanalysis of stored development predictions. No new model calls."""
import gzip, json, random, statistics
from pathlib import Path
from backend.contracts import compare, verify


def paired():
    d=json.loads(gzip.decompress(Path("evidence/paired.json.gz").read_bytes()))
    rows=d["evidence"]
    effects=[]
    trials=[]
    for trial in d["study"]:
        if trial["arm"]!="darwin":
            continue
        seed=trial["seed"]
        keys=[rows[i]["case"] for i in trial["baseline"]]
        grid={}
        for r in rows.values():
            if r["case"] in keys and r["seed"]==seed:
                grid.setdefault(tuple(r["genes"]),{})[r["case"]]=r
        grid={g:c for g,c in grid.items() if len(c)==len(keys)}
        if len(grid)<5: raise ValueError("Missing full development predictions")
        factorial=[(),("defaults",),("schema",),("defaults","schema")]
        for k in keys:
            base,defaults,schema,both=[int(grid[g][k]["passed"]) for g in factorial]
            effects.append(dict(seed=seed,case=k,scores=[base,defaults,schema,both],
                                interaction=both-defaults-schema+base))
        # Cross-family transfer: rank repairs from OTHER families only.
        for family in sorted({k.split("/")[0] for k in keys}):
            train=[k for k in keys if not k.startswith(family+"/")]
            test=[k for k in keys if k not in train]
            def rank(g):
                wins=sum(grid[g][k]["passed"] and not grid[()][k]["passed"] for k in train)
                losses=sum(not grid[g][k]["passed"] and grid[()][k]["passed"] for k in train)
                return losses,-wins
            for order in range(10):
                options=sorted(g for g in grid if g)
                random.Random(seed*100+order).shuffle(options)
                for memory in (False,True):
                    selected=sorted(options,key=rank)[:2] if memory else options[:2]
                    probes=[grid[g][k] for g in selected for k in test]
                    trials.append(dict(seed=seed,order=order,family=family,memory=memory,
                        configs=selected,calls=len(probes),passed=sum(r["passed"] for r in probes),
                        lost=sum(grid[()][r["case"]]["passed"] and not r["passed"] for r in probes),
                        tokens=sum(r["input"]+r["output"] for r in probes),
                        ids=[r["id"] for r in probes]))
    return effects,trials


def report():
    effects,trials=paired()
    totals=[]
    for memory in (False,True):
        group=[t for t in trials if t["memory"]==memory]
        totals.append({k:sum(t[k] for t in group) for k in ("calls","passed","lost","tokens")})
    # Prospective breaking change, never modify the underlying files.
    source=Path("backend/engine.py").read_text()
    modified=source.replace("def optimize(cases, chat, *,","def optimize(cases, chat, *, approval,",1)
    if modified==source: raise ValueError("Source drift")
    paths=["backend/audit.py","tests/test_engine.py"]
    findings=compare(source,modified,{k:Path(k).read_text() for k in paths},"optimize")
    result=dict(official=False,physical_calls=0,totals=totals,trials=trials,
                interaction=effects,simulated_change="require approval on optimize",findings=findings)
    Path("evidence/transfer.json").write_text(json.dumps(result,indent=1)+"\n")
    print(totals,findings[:2],len(findings),sum(e["interaction"] for e in effects))
    return result


def summary(raw, transfer):
    rows=raw["rows"]
    parts=[]
    for name in ("development","variants","fresh"):
        section=[r for r in rows if r["split"]==name]
        summary={"name":name}
        for metric in ["original","passed","tool_only"]:
            values=[sum(r[metric] for r in section if r["seed"]==s) for s in (11,23,41)]
            summary[metric]=values
            summary[metric+"_sd"]=round(statistics.stdev(values),3)
        summary["count"]=len(section)//3
        parts.append(summary)
    live=json.loads(gzip.decompress(Path("evidence/inference.json.gz").read_bytes()))
    replay=json.loads(gzip.decompress(Path("evidence/equals.json.gz").read_bytes()))
    if len(rows)!=150 or len(live["spans"])!=17 or len(replay["spans"])!=151: raise ValueError("Incomplete evidence")
    compact=dict(parts=parts,trace=live["trace"],replay=replay["trace"],calls=len(rows),
        losses=sum(r["original"] and not r["passed"] for r in rows),
        milliseconds=sum(r["ms"] for r in rows),findings=transfer["findings"],
        totals=transfer["totals"],examples=[r for r in rows if r["seed"]==11])
    print(parts,compact["losses"],raw["trace"],compact["milliseconds"])
    Path("ui/src/contracts.json").write_text(json.dumps(compact,indent=2)+"\n")


if __name__=="__main__":
    transfer=report()
    raw=Path("evidence/contracts.json.gz")
    if raw.exists(): summary(json.loads(gzip.decompress(raw.read_bytes())),transfer)
