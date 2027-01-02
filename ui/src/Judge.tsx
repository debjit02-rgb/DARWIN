import { useEffect, useState } from "react";
import { Mark } from "./Orbit";
import { Art } from "./Plates";
import data from "./study.json";
import trials from "./repair-review.json";

import bundled from "./evidence-v1.json";
import { loadEvidence } from "./evidence";

let snapshot: ReturnType<typeof loadEvidence> | undefined;
function useEvidence() {
  const [state,setState] = useState({report:bundled,source:"Bundled"});
  useEffect(() => {
    snapshot ??= loadEvidence(document.documentElement.dataset);
    void snapshot.then(setState);
  },[]);
  return state;
}
const passes = (rows: typeof data.dev) => rows.filter(x => x.passed).length;
const fixed = data.dev.filter(x => x.passed && x.before !== x.expected);
const example = fixed.find(x => x.key === "DARWIN/evolve")!;
const lost = data.dev.find(x => !x.passed && x.before === x.expected)!;
const steps = [
  ["Baseline", "Which arguments are required?", "Qwen reads a Python signature and lists the arguments a caller must supply. Each answer must match exactly."],
  ["Diagnosis", "Optional inputs slipped in.", "In evolve(), budget and score already have defaults. Qwen listed both as required. A caller can leave them out."],
  ["Optimization", "Two changes fixed ten answers.", "DARWIN tested alternative instructions and output formats. The winner skips defaults and returns a structured list of names."],
  ["Regression", "One correct answer broke.", "The new policy says quantiles needs nothing. It still needs data. A higher overall score hid this regression."],
  ["Decision", "Keep the original policy.", "The candidate also missed a required keyword in a paired test. DARWIN blocks release when a working case breaks."]
];

export function Judge() {
  const {report,source} = useEvidence();
  const trial = report.trials.find(t=>t.arm==="darwin" && t.seed===data.seed)!;
  const dev = trial.development;
  const [step, setStep] = useState(0);
  const [playing, play] = useState(() => !matchMedia("(prefers-reduced-motion: reduce)").matches);
  const last = step === steps.length - 1;
  function seek(i: number) {
    setStep(i);
    play(false);
  }
  useEffect(() => {
    if (!playing || last) return;
    const timer = setTimeout(() => setStep(step + 1), 9000);
    return () => clearTimeout(timer);
  }, [playing, step, last]);
  const sample = step === 3 ? lost : example;
  const [name, title, copy] = steps[step];
  return <main className="judge">
    <div className="judgeTop">
      <a href="#overview" className="brand"><Mark/> DARWIN</a>
      <small>Judge Mode / 45s</small><a href="#/lab">Laboratory ↗</a>
    </div>
    <nav aria-label="Judge steps">{steps.map(([label], i) =>
      <button key={label} aria-label={label} aria-current={i===step?"step":undefined}
        onClick={() => seek(i)}>0{i+1} <span>{label}</span></button>
    )}</nav>
    <div className="judgeStage">
      <section key={step} aria-live="polite">
        <small>0{step+1} / {name}</small><h1>{title}</h1><p>{copy}</p>
      </section>
      <div className="judgeVisual">
        <Art index={[0,1,2,6,9][step]}/>
        <div className="readout" key={name}>
          {last ? <>
            <small>{trial.blocked?"Release blocked":"Historical checks passed"}</small>
            {[dev,trial.reserved,{candidate:passes(data.twins),total:data.twins.length}].map((rows,i) =>
              <div className="reading" key={i}>{["Development","Reserved","Twin checks"][i]}
                <strong>{rows.candidate}/{rows.total}</strong></div>)}
            <div className="reading">Development loss<strong>{lost.key.split("/")[1]}</strong></div>
          </> : step===0 || step===2 ? <>
            <small>Development · exact matches</small>
            <strong className="judgeScore">{step ? dev.candidate : dev.baseline} / {dev.total}</strong>
            <div className="judgeGrid" aria-hidden="true">{data.dev.map(r => {
              const ok = step ? r.passed : r.before === r.expected;
              return <span key={r.key} data-pass={ok}>{ok ? "✓" : "×"}</span>
            })}</div>
            <div>{step ? dev.fixes+" fixed · "+dev.regressions+" lost" : "Original prompt"}</div>
          </> : <>
            <small>{sample.key}</small><code>{sample.question.split("Signature: ")[1]}</code>
            <small>{step===3?"Candidate":"Original"}</small><code>{step===3?sample.after:sample.before}</code>
            <small>Expected</small><code>{sample.expected}</code>
          </>}
        </div>
      </div>
    </div>
    <div className="judgeBottom">
      <small>Recorded {report.model} · Seed {trial.seed} · Internal / {source}</small>
      <div>
        <button onClick={()=>seek(step-1)} disabled={!step}>Back</button>
        {last ? <>
          <button onClick={()=>{setStep(0); play(true)}}>Replay</button>
          <a className="solid" href="#/lab/efficiency">Compare costs ↗</a>
        </> : <>
          <button onClick={()=>play(!playing)}>{playing?"Pause":"Play"}</button>
          <button className="solid" onClick={()=>seek(step+1)}>Next →</button>
        </>}
      </div>
    </div>
    <div className="judgeLinks"><a className="judgeSource" href="#/lab/models">Inspect the recorded answers ↗</a>
    <a className="judgeSource" href="#/lab/evidence">Future AGI evidence ↗</a></div>
  </main>
}

const repair = [false,true].map(enabled => {
  const runs = trials.filter(t => t.enabled === enabled);
  const sum = (fn:(r:typeof runs[number])=>number) => runs.reduce((n,r)=>n+fn(r),0);
  return {
    name:enabled?"Repair on":"Repair off",
    correct:sum(r=>r.scores[r.selected]), total:runs.length*10, base:sum(r=>r.scores[0]),
    loss:sum(r=>r.losses.length+r.reserved_losses.length),
    tokens:sum(r=>r.input+r.output), calls:sum(r=>r.calls)
  }
});

const names: Record<string,string> = {
  control:"Original", basic:"Basic prompt", random:"Random", darwin:"DARWIN",
  no_memory:"Without memory", no_twins:"Without twins", fixed:"Fixed", successes:"Success history",
  failures:"Failure history", memory:"Full history", adaptive:"Adaptive", both:"History + adaptive",
  invoice:"Invoices",support:"Support",schedule:"Scheduling",release:"Approvals",source:"Python signatures"
};

function Pair({label,score}:{label:string;score:typeof bundled.trials[number]["development"]}) {
  return <div className="evidencePair"><strong>{label}</strong>
    <span>{score.baseline} → {score.candidate} / {score.total}</span>
    <span>{score.gain_pp>0?"+":""}{score.gain_pp} pp</span>
    <span>{score.fixes} fixed · {score.regressions} lost</span></div>
}

function Sources({files}:{files:(keyof typeof bundled.sources)[]}) {
  const {report}=useEvidence();
  return <details className="receipts"><summary>Source files &amp; SHA-256</summary>
    {files.map(file=><p key={file}><a className="link" href={report.sources[file].url}>{file} ↗</a>
      <code>{report.sources[file].sha256}</code></p>)}</details>
}

export function EvidenceCentre() {
  const {report,source}=useEvidence();
  const {native_controls,local_equals_demos}=report.future_agi;
  return <section className="costs">
    <small>{source} · Recorded evidence v{report.version} · Unofficial</small>
    <h3>Hosted Equals controls</h3>
    <p>Two synthetic checks tested case-sensitive matching on Future AGI. The mismatch should fail. These IDs come from the recorded receipt, with no live dashboard lookup or Observe tracing.</p>
    <div className="controls">
      {native_controls.map(c=><article key={c.id}>
        <small>{c.verified && c.expected===c.observed?"✓ Verified":"Check required"}</small>
        <h3>{c.control==="exact"?"Exact match":"Case mismatch"}</h3>
        <p>Expected {c.expected} · Observed {c.observed}</p>
        <code>{c.id}</code></article>)}</div>
    <Sources files={["native-controls.json"]}/>
    <h3>Local Equals demonstrations</h3>
    <p>Deterministic agents scored locally with Equals. These demonstrations are separate from the hosted controls and Qwen study.</p>
    {local_equals_demos.map(d=><article className="demoEvidence" key={d.task}>
      <small>{names[d.task]} · {d.calls} of {d.budget} calls</small>
      <Pair label="Development" score={d.development}/><Pair label="Reserved" score={d.reserved}/></article>)}
    <Sources files={["release-fi.json","source-fi.json"]}/>
    <a className="link" href="#/lab/efficiency">Compare Qwen strategies ↗</a>
  </section>
}

function Bars({labels,rows}:{labels:string[];rows:{name:string;values:number[]}[]}) {
  const [metric,setMetric]=useState(0);
  const label=labels[metric];
  const max=label==="Accuracy"?100:Math.max(1,...rows.map(r=>Math.abs(r.values[metric])));
  return <>
    <div className="metrics">{labels.map((name,i)=><button key={name} aria-pressed={metric===i} onClick={()=>setMetric(i)}>{name}</button>)}</div>
    <figure aria-label={label}><figcaption>{label==="Efficiency"?"Net additional correct answers per 100 calls":label}</figcaption>
      {rows.map(({name,values})=>{
        const v=values[metric];
        return <div className="costLine" key={name}><span>{name}</span>
          <div><i data-negative={v<0} style={{width:100*Math.abs(v)/max+"%"}}/></div>
          <strong>{v.toLocaleString("en-US",{maximumFractionDigits:2})}{["Accuracy","Savings"].includes(label)?"%":""}</strong></div>
      })}</figure>
  </>
}

export function Efficiency() {
  const {report,source}=useEvidence();
  const [mode,setMode]=useState("0");
  const [seed,setSeed]=useState(11);
  const [split,setSplit]=useState<"development"|"reserved">("development");
  const [arm,setArm]=useState("darwin");
  const series=report.trials.filter(t=>t.seed===seed);
  const selected=series.find(t=>t.arm===arm)!;
  const replay=report.replay;
  return <section className="costs">
    <small>Recorded {report.model} · Internal evidence · {mode==="1"?"Frozen repair study":source+" v1"}</small>
    <div className="filters">
      <label>Study<select aria-label="Study" value={mode} onChange={e=>setMode(e.target.value)}>
        <option value="0">Six strategies</option><option value="1">Repair on vs off / 2 seeds</option>
        <option value="2">Public tasks</option><option value="3">Budget replay</option></select></label>
      {mode==="0"&&<>
        <label>Seed<select aria-label="Seed" value={seed} onChange={e=>setSeed(+e.target.value)}>{[...new Set(report.trials.map(t=>t.seed))].map(n=><option key={n}>{n}</option>)}</select></label>
        <label>Split<select aria-label="Split" value={split} onChange={e=>setSplit(e.target.value==="reserved"?"reserved":"development")}><option value="development">Development</option><option value="reserved">Reserved</option></select></label>
        <label>Inspect<select aria-label="Inspect" value={arm} onChange={e=>setArm(e.target.value)}>{series.map(t=><option key={t.arm} value={t.arm}>{names[t.arm]}</option>)}</select></label></>}
    </div>
    {mode==="0"?<>
      <Pair label={names[arm]} score={selected[split]}/>
      <Bars key={mode} labels={["Accuracy","Fixes","Regressions","Tokens","Logical calls","Efficiency","Ledger ms"]} rows={series.map(t=>{
        const s=t[split];
        return {name:names[t.arm],values:[100*s.candidate/s.total,s.fixes,s.regressions,t.tokens,t.logical_calls,100*(s.candidate-s.baseline)/t.logical_calls,t.ledger_ms]}
      })}/>
      <p>{names[arm]} · Historical release {selected.blocked?"blocked":"allowed"}. Accuracy uses the selected split. Whole-trial costs charge cached work to each strategy. Ledger time does not measure live latency or billing.</p>
      <Sources files={["paired.json.gz"]}/><a className="link" href="#/lab/models">Inspect recorded answers ↗</a>
    </>:mode==="1"?<>
      <Bars key={mode} labels={["Accuracy","Regressions","Tokens","Inference calls","Efficiency"]} rows={repair.map(r=>({name:r.name,values:[100*r.correct/r.total,r.loss,r.tokens,r.calls,100*(r.correct-r.base)/r.calls]}))}/>
      <p>Two seeds on ten repeated development inputs. Both selected 8/20 and kept the original policy after checks. The single repair restored two of three lost answers. Regressions count selected losses across both splits.</p>
      <a className="link" href="https://github.com/debjit02-rgb/DARWIN/blob/e70aced28099502b65a126709c3511909ea5fef6/REPAIR-REVIEW.md">Frozen repair evaluation ↗</a>
    </>:mode==="2"?<>
      <p>Original versus explicit instructions. Two invoice fixes were offset by two scheduling losses. This public prompt comparison did not use automatic repair.</p>
      {report.domains.map(d=><article className="demoEvidence" key={d.task}>
        <Pair label={names[d.task]} score={d.scores}/>
        {[d.usage.base,d.usage.explicit].map((u,i)=><small key={i}>{i?"Explicit":"Original"} · {u.calls} calls · {u.tokens} tokens · median {u.median_ms} ms</small>)}</article>)}
      <Sources files={["release-public-tasks.json"]}/>
    </>:<>
      <p>{replay.matched_trials} matched trials · {replay.arms[0].appearances.total} repeated appearances · {replay.new_calls} new calls. Savings include independent fold histories relative to fixed search. Negative savings mean extra work. Prediction tokens exclude proposals.</p>
      <Bars key={mode} labels={["Savings","Logical calls","Calls with history","Prediction tokens","Accuracy","Fixes","Regressions"]} rows={replay.arms.map(r=>({name:names[r.arm],values:[r.savings_pct,r.logical_calls,r.calls_with_history,r.prediction_tokens,100*r.appearances.candidate/r.appearances.total,r.appearances.fixes,r.appearances.regressions]}))}/>
      <Sources files={["budget-study.json"]}/>
    </>}
    <p><a className="link" href="#/lab/evidence">Future AGI evidence ↗</a></p>
  </section>
}
