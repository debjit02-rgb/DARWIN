import { useEffect, useState } from "react";
import {
  type Run,
  type Demo,
  type Candidate,
  pad,
  title,
  id,
  dev,
  mutant,
  delta,
  reason,
  status,
  descriptions,
} from "./model.ts";

export const decide = (b: boolean) => (b ? "Release" : "Hold");
const explanations: Record<string, string> = {
  original: "Two distinct people approved and all checks passed.",
  duplicate: "Ana voted twice. Two rows still represent just one person.",
  reordered: "Changing order and repeating Ana leaves two distinct people.",
  veto: "A failed check overrides every approval.",
  single: "One person cannot satisfy a two-person quorum.",
  none: "There are no approvals.",
  second: "A different pair of approvers meets the same rule.",
};
export function Twins({
  demo,
  initial = "duplicate",
  candidate = "drops_veto",
}: {
  demo: Demo;
  initial?: string;
  candidate?: string;
}) {
  const [name, N] = useState(initial),
    [policy, P] = useState(candidate);
  const twin = demo.cases.find((x) => x.name === name)!,
    original = demo.cases[0];
  return (
    <div className="twins">
      <div className="row tools">
        <label>
          Change the input
          <select value={name} onChange={(e) => N(e.target.value)}>
            {demo.cases.slice(1).map((c) => (
              <option key={c.name} value={c.name}>
                {title(c.name)}
              </option>
            ))}
          </select>
        </label>
        <label>
          Test a repair
          <select value={policy} onChange={(e) => P(e.target.value)}>
            {Object.keys(demo.results)
              .slice(1)
              .map((k) => (
                <option key={k} value={k}>
                  {title(k)}
                </option>
              ))}
          </select>
        </label>
      </div>
      <div className="pair" aria-live="polite">
        {[original, twin].map((c, i) => (
          <article key={c.name}>
            <small>
              0{i + 1} / {c.name}
            </small>
            <h3>
              {c.approvals.length ? (
                c.approvals.map((n, j) => (
                  <span key={j}>
                    {j ? " + " : ""}
                    <mark
                      className={
                        n !== [twin, original][i].approvals[j] ? "changed" : ""
                      }
                    >
                      {n}
                    </mark>
                  </span>
                ))
              ) : (
                <mark className="changed">Nobody</mark>
              )}
            </h3>
            <p>
              <mark className={twin.green !== original.green ? "changed" : ""}>
                Checks {c.green ? "passed" : "failed"}
              </mark>
            </p>
            <div className="line">
              Expected <strong>{decide(c.expected)}</strong>
            </div>
            {["baseline", policy].map((k) => {
              const answer = demo.answers[k][c.name],
                ok = answer === c.expected;
              return (
                <div key={k} className="line">
                  <span>{title(k)}</span>
                  <strong className={ok ? "good" : "bad"}>
                    {decide(answer)} · {ok ? "Pass" : "Fail"}
                  </strong>
                </div>
              );
            })}
          </article>
        ))}
      </div>
      <p>
        {explanations[name]}{" "}
        {demo.answers[policy][name] !== twin.expected
          ? policy === "drops_veto"
            ? "This repair ignores the veto."
            : "This policy blocks valid releases too."
          : "The repair gets this twin right."}
      </p>
    </div>
  );
}
const steps = [
  "Import baseline",
  "Evaluate behavior",
  "Identify weaknesses",
  "Generate candidates",
  "Compare evaluations",
  "Detect regressions",
  "Eliminate weaker candidates",
  "Select by development rank",
];
export function Engine({
  run: r,
  inspect,
}: {
  run: Run;
  inspect: (c: Candidate) => void;
}) {
  const [step, S] = useState(0),
    [playing, P] = useState(false),
    [started, begin] = useState(false);
  const base = r.candidates[0],
    best = r.candidates[r.selected],
    weak = r.candidates.find((c) => !c.eligible),
    first = r.candidates[1];
  const c =
    step < 3 ? base : step === 3 ? first : step < 7 && weak ? weak : best;
  const missing = dev(r).filter((e, i) => base.answers[i] !== e.expected);
  const notes = [
    "Start from the unchanged policy with all flags off.",
    base.passed + " of " + r.size + " development cases passed.",
    missing.map((e) => e.name).join(" · ") || "All development cases passed.",
    "Add one flag to an eligible parent. " +
      id(first.id) +
      " adds " +
      title(mutant(r, first)) +
      ".",
    r.candidates.length +
      " configurations faced the same " +
      r.size +
      " development cases.",
    weak
      ? "New losses in " +
        id(weak.id) +
        " include " +
        weak.losses.join(", ") +
        "."
      : "No disqualifying losses observed.",
    weak ? reason(r, weak) : "Every tested policy is eligible.",
    reason(r, best) +
      " Reserved result " +
      r.reserved.selected +
      "/" +
      r.reserved.size +
      ".",
  ];
  useEffect(() => {
    if (!playing) return;
    const timer = setTimeout(() => {
      if (step >= 6) P(false);
      S(Math.min(7, step + 1));
    }, 2900);
    return () => clearTimeout(timer);
  }, [step, playing]);
  function go(n: number) {
    P(false);
    S(n);
    begin(n > 0);
  }
  return (
    <div className="engine grid">
      <div>
        <small>02 / Recorded search / {r.task}</small>
        <h2>Evolution engine</h2>
        <label className="stepPicker">Replay step
          <select value={step} onChange={(e) => go(Number(e.target.value))}>
            {steps.map((s,i) => <option key={s} value={i}>{pad(i + 1)} / {s}</option>)}
          </select>
        </label>
        {steps.map((s, i) => (
          <button
            key={s}
            className="step"
            aria-pressed={step === i}
            onClick={() => go(i)}
          >
            <span>{pad(i + 1)}</span>
            {s}
            <span>{i === step ? "↗" : ""}</span>
          </button>
        ))}
      </div>
      <div className="screen">
        <div className="caseSummary" key={c.id}>
          <div className="row between">
            <small>Development cases</small>
            <small>Step {pad(step + 1)} / {pad(steps.length)}</small>
          </div>
          <div className="row between">
            <b>{id(c.id)}</b>
            <strong>{c.passed}<em> / {r.size}</em></strong>
          </div>
          <div className="caseStrip" aria-hidden="true">
            {dev(r).map((e,i) => <span key={e.name} className={e.expected === c.answers[i] ? "pass" : "miss"} />)}
          </div>
          <div className="row between">
            <small className="good">{c.passed} passed</small>
            <small className="bad">{r.size - c.passed} failed</small>
          </div>
        </div>
        <div aria-live="polite">
          <small>
            Generation {c.flags.length} · {c.blockers.length} critical losses
          </small>
          <p>{notes[step]}</p>
        </div>
        <div className="row">
          <button
            onClick={() => {
              if (step === 7) S(0);
              begin(true);
              P(!playing);
            }}
          >
            {playing
              ? "Pause"
              : step === 7
                ? "Replay"
                : started
                  ? "Resume"
                  : "Start"}
          </button>
          <button disabled={step === 7} onClick={() => go(step + 1)}>
            Next step →
          </button>
          <button onClick={() => go(0)}>Reset</button>
          <button onClick={() => inspect(c)}>Inspect {id(c.id)} ↗</button>
        </div>
      </div>
    </div>
  );
}
export function Autopsy({
  run: r,
  c,
  compare,
}: {
  run: Run;
  c: Candidate;
  compare?: Candidate;
}) {
  const parent = r.candidates[c.parent ?? 0],
    ref = compare ?? parent,
    flag = mutant(r, c);
  const rows = dev(r)
    .map((e, i) => ({ e, i }))
    .sort((a, b) => Number(b.e.critical) - Number(a.e.critical));
  return (
    <article className="report">
      <small>
        G{c.flags.length} / Parent {c.parent === null ? "—" : id(c.parent)} /{" "}
        {status(r, c)}
      </small>
      <h3>
        {id(c.id)} · {title(flag)}
      </h3>
      <p>
        {descriptions[flag] ?? "Unchanged reference behavior."} {reason(r, c)}
      </p>
      <div className="line">
        Development{" "}
        <strong>
          {c.passed}/{r.size} ({delta(c.passed - ref.passed)} vs {id(ref.id)})
        </strong>
      </div>
      {c.id === r.selected && (
        <details className="heldOut">
          <summary>Held-out cases · {r.reserved.baseline}/{r.reserved.size} → {r.reserved.selected}/{r.reserved.size}</summary>
          <p>These cases were scored after selection. Each row compares the baseline with {id(c.id)}.</p>
          {r.evidence.filter(e => e.reserved).map(e => (
            <div className="line" key={e.name}>
              <span>{e.name}</span>
              <strong className={e.after === e.expected ? "good" : "bad"}>
                {e.before === e.expected ? "Pass" : "Fail"} → {e.after === e.expected ? "Pass" : "Fail"}
              </strong>
            </div>
          ))}
        </details>
      )}
      <div className="line">
        Complete families <strong>{c.families.join(", ") || "None"}</strong>
      </div>
      <div className="line">
        Inherited{" "}
        <strong>{parent.flags.map(title).join(", ") || "None"}</strong>
      </div>
      <div className="line">
        Wins vs baseline <strong>{c.wins.join(", ") || "None"}</strong>
      </div>
      <div className={"line " + (c.blockers.length ? "bad" : "")}>
        Critical losses <strong>{c.blockers.join(", ") || "None"}</strong>
      </div>
      <details>
        <summary>Behavior changes vs {id(ref.id)}</summary>
        {rows.filter(({ i }) => ref.answers[i] !== c.answers[i]).length ===
          0 && <p>No changed responses.</p>}
        {rows
          .filter(({ i }) => ref.answers[i] !== c.answers[i])
          .map(({ e, i }) => (
            <div key={e.name} className="line">
              {e.name} · {ref.answers[i]} → {c.answers[i]}
              <strong className={c.answers[i] === e.expected ? "good" : "bad"}>
                {c.answers[i] === e.expected ? "Now correct" : "Now incorrect"}
              </strong>
            </div>
          ))}
      </details>
      <details>
        <summary>Configuration difference</summary>
        <div className="pair">
          {[ref, c].map((item, i) => (
            <div key={i}>
              <small>{id(item.id)}</small>
              {r.genes.map((f) => (
                <p key={f}>
                  <mark
                    className={
                      ref.flags.includes(f) !== c.flags.includes(f)
                        ? "changed"
                        : ""
                    }
                  >
                    {item.flags.includes(f) ? "+ " : "− "}
                    {f}
                  </mark>
                </p>
              ))}
            </div>
          ))}
        </div>
      </details>
      <details open>
        <summary>Case evidence vs {id(ref.id)}</summary>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Case</th>
                <th>Expected</th>
                <th>{id(ref.id)}</th>
                <th>{id(c.id)}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map(({ e, i }) => (
                <tr key={e.name}>
                  <td>
                    {e.name}
                    {e.critical ? " · Critical" : ""}
                  </td>
                  <td>{e.expected}</td>
                  {[ref, c].map((a, k) => (
                    <td
                      key={k}
                      className={a.answers[i] === e.expected ? "good" : "bad"}
                    >
                      {a.answers[i]} {a.answers[i] === e.expected ? "✓" : "×"}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
      {c.losses.length > 0 && (
        <a className="link" href="#/lab/regressions">
          Open regression ledger ↗
        </a>
      )}
    </article>
  );
}
