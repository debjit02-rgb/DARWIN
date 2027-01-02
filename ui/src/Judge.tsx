import { useEffect, useState } from "react";
import { Mark } from "./Orbit";
import { Art } from "./Plates";
import data from "./study.json";
import trials from "./repair-review.json";

const baseline = data.dev.filter(x => x.before === x.expected).length;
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
            <small>Release blocked</small>
            {[data.dev,data.hold,data.twins].map((rows,i) =>
              <div className="reading" key={i}>{["Development","Reserved","Twin checks"][i]}
                <strong>{passes(rows)}/{rows.length}</strong></div>)}
            <div className="reading">Development loss<strong>{lost.key.split("/")[1]}</strong></div>
          </> : step===0 || step===2 ? <>
            <small>Development · exact matches</small>
            <strong className="judgeScore">{step ? passes(data.dev) : baseline} / {data.dev.length}</strong>
            <div className="judgeGrid" aria-hidden="true">{data.dev.map(r => {
              const ok = step ? r.passed : r.before === r.expected;
              return <span key={r.key} data-pass={ok}>{ok ? "✓" : "×"}</span>
            })}</div>
            <div>{step ? fixed.length+" fixed · 1 lost" : "Original prompt"}</div>
          </> : <>
            <small>{sample.key}</small><code>{sample.question.split("Signature: ")[1]}</code>
            <small>{step===3?"Candidate":"Original"}</small><code>{step===3?sample.after:sample.before}</code>
            <small>Expected</small><code>{sample.expected}</code>
          </>}
        </div>
      </div>
    </div>
    <div className="judgeBottom">
      <small>Recorded Qwen2.5 7B · Seed {data.seed} · Internal study</small>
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
    <a className="judgeSource" href="#/lab/models">Inspect the recorded answers ↗</a>
  </main>
}

const labels = ["Accuracy","Regressions","Tokens","Inference calls","Efficiency"];
const strategies = ["Original","Basic prompt","Random","DARWIN","Without memory","Without twins"];
const study = data.table.map((r,i) => ({
  name:strategies[i], correct:r.dev*3, total:data.dev.length*3, base:baseline*3,
  loss:r.regressions, tokens:r.tokens, calls:r.calls
}));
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

export function Efficiency() {
  const [metric,choose] = useState(0);
  const [paired,setPaired] = useState(false);
  const rows = paired ? repair : study;
  const values = rows.map(r=>[100*r.correct/r.total,r.loss,r.tokens,r.calls,100*(r.correct-r.base)/r.calls][metric]);
  const max = metric===0 ? 100 : Math.max(1,...values);
  return <section className="costs">
    <label>Recorded Qwen2.5 7B · Internal evidence
      <select value={Number(paired)} onChange={e=>setPaired(e.target.value==="1")}>
        <option value="0">Six strategies / 3 seeds</option>
        <option value="1">Repair on vs off / 2 seeds</option>
      </select>
    </label>
    <div className="metrics">{labels.map((name,i)=>
      <button key={name} aria-pressed={metric===i} onClick={()=>choose(i)}>{name}</button>)}</div>
    <figure aria-label={labels[metric]}>
      <figcaption>{["Development exact match across repeated cases","Lost baseline successes on development and reserved cases","Total input and output tokens","Total model calls","Net additional correct development answers per 100 calls"][metric]}</figcaption>
      {rows.map((r,i)=><div className="costLine" key={r.name}>
        <span>{r.name}</span><div><i style={{width:100*values[i]/max+"%"}}/></div>
        <strong>{metric===0?values[i].toFixed(1)+"%":metric===4?values[i].toFixed(2):values[i].toLocaleString("en-US")}</strong>
      </div>)}
    </figure>
    <p>{paired?"Two runs per arm on ten repeated examples. Both selected 8/20 and kept the original policy after checks. Repair restored two of three lost answers in its one attempt.":"Three runs per strategy on 18 repeated examples. Costs include reused responses at their recorded value. DARWIN lost the same development case in each run. Skipping twins removes a safety check."}</p>
    <p>Accuracy measures the selected candidate before release. Efficiency divides the gain over baseline by all calls, including checks. Samples and budgets differ between studies.</p>
    <a className="link" href={paired?"https://github.com/debjit02-rgb/DARWIN/blob/e70aced28099502b65a126709c3511909ea5fef6/REPAIR-REVIEW.md":"#/lab/models"}>Inspect evidence ↗</a>
  </section>
}
