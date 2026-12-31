import { useState } from "react";
import report from "./contracts.json";
import { download } from "./model";

export function ContractEvidence() {
  const [index, select] = useState(() =>
    Math.max(0, report.examples.findIndex(x => !x.original && x.key.endsWith("/required"))));
  const row = report.examples[index];
  const [shuffle, memory] = report.totals;
  return (
    <details>
      <summary>Can a Python checker catch the mistake?</summary>
      <p>Separate internal study · Qwen3 0.6B on CPU · {report.calls} recorded calls.
        A Python tool reads the signature and replaces inconsistent answers. The
        tool also works alone. This measures the value of checking, not model learning.</p>
      <div className="grid">
        {report.parts.map(part => (
          <article key={part.name} className="report">
            <small>{part.name} · out of {part.count}</small>
            <p>Model · {part.original.join(" / ")}</p>
            <p>Checked · {part.passed.join(" / ")}</p>
            <p>Tool only · {part.tool_only.join(" / ")}</p>
          </article>
        ))}
      </div>
      <p>Scores follow seeds 11, 23 and 41. Previously correct answers lost · {report.losses}.</p>
      <div className="inspect">
        <label>Inspect a case from seed 11
          <select value={index} onChange={e => select(Number(e.target.value))}>
            {report.examples.map((example,i) => (
              <option value={i} key={example.key}>{example.split} · {example.key}</option>
            ))}
          </select>
        </label>
        <code>{row.question}</code>
        <div className="grid">
          <article><small>Model</small><code>{row.before}</code></article>
          <article><small>Checked</small><code>{row.after}</code></article>
          <article><small>Expected</small><code>{row.expected}</code></article>
        </div>
      </div>
      <h3>Who would break?</h3>
      <p>Proposed change only. Requiring a new keyword called approval on DARWIN’s
        optimize function would break these direct calls in two scanned files.</p>
      {report.findings.map(x => <div className="line" key={x.path+x.line}>
        <span>{x.path} · line {x.line}</span><strong className="bad">{x.status}</strong></div>)}
      <p>Local Future AGI · separate eight-call inference check</p>
      <code>{report.trace}</code>
      <p>Local Equals replay · 150 model and checked pairs</p>
      <code>{report.replay}</code>
      <button onClick={() => download(report,"contract-summary")}>Save comparison ↓</button>
      <h3>When memory hurts</h3>
      <p>Separate 7B replay. Ranking settings by other families passed {memory.passed}/{memory.calls}
        {" "}predictions. Shuffling passed {shuffle.passed}/{shuffle.calls}. Reused predictions
        are correlated. The live worker skips repeated failed changes within the same suite instead.</p>
    </details>
  );
}
