import { useState } from "react";
import {
  type Run,
  type Candidate,
  id,
  mutant,
  status,
  descriptions,
  title,
  delta,
  dev,
  findLosses,
  sameFlags,
  lineage,
  download,
  tasks,
} from "./model.ts";
import { Mark, Orbit } from "./Orbit";
export type Panel = { run: Run; inspect: (c: Candidate) => void };
export function Summary({ run: r, inspect }: Panel) {
  const [point, S] = useState(r.selected),
    [g, G] = useState(""),
    [q, Q] = useState("");
  const c = r.candidates[point],
    base = r.candidates[0],
    best = r.candidates[r.selected];
  const rows = r.candidates.filter(
    (a) =>
      (!g || String(a.flags.length) === g) &&
      [id(a.id), status(r, a), ...a.flags]
        .join(" ")
        .toLowerCase()
        .includes(q.toLowerCase()),
  );
  const x = (a: Candidate) =>
      3 + (94 * a.id) / Math.max(1, r.candidates.length - 1),
    y = (a: Candidate) => 90 - (77 * a.passed) / r.size;
  const generations = [...new Set(r.candidates.map((a) => a.flags.length))];
  return (
    <>
      <div className="resultStrip">
        <div>
          <small>
            Development · {id(base.id)} to {id(best.id)}
          </small>
          <strong>
            {base.passed} <span>→</span> {best.passed}
            <em> / {r.size}</em>
          </strong>
        </div>
        <div>
          <small>
            Reserved · {id(base.id)} to {id(best.id)}
          </small>
          <strong>
            {r.reserved.baseline} <span>→</span> {r.reserved.selected}
            <em> / {r.reserved.size}</em>
          </strong>
        </div>
        <a href="#/lab/champion">Inspect {id(best.id)} ↗</a>
      </div>
      <div className="metrics">
        {[
          ["Candidates", r.candidates.length],
          ["Generations", Math.max(...generations)],
          [
            "Critical losses · all candidates",
            findLosses(r).filter((x) => x.e.critical).length,
          ],
          ["Calls", r.calls + "/" + r.budget],
        ].map(([h, v]) => (
          <div key={h}>
            <small>{h}</small>
            <b>{v}</b>
          </div>
        ))}
      </div>
      <div className="row between graphHead">
        <h3>Development passes</h3>
        <small>In evaluation order</small>
      </div>
      <div className="chart">
        <div className="axis" aria-hidden="true">
          {[r.size, Math.floor(r.size / 2), 0].map((value) => (
            <span key={value} style={{ top: 90 - (77 * value) / r.size + "%" }}>
              {value}
            </span>
          ))}
        </div>
        <div className="plot">
          <svg
            viewBox="0 0 100 100"
            preserveAspectRatio="none"
            aria-hidden="true"
          >
            {[r.size, Math.floor(r.size / 2), 0].map((value) => (
              <path
                key={value}
                d={"M0 " + (90 - (77 * value) / r.size) + " H100"}
                stroke="var(--rule)"
                vectorEffect="non-scaling-stroke"
              />
            ))}
            <path
              d={"M0 " + y(base) + " H100"}
              stroke="#8c887c"
              strokeDasharray="4 4"
              vectorEffect="non-scaling-stroke"
            />
            <polyline
              points={r.candidates.map((a) => x(a) + "," + y(a)).join(" ")}
              stroke="currentColor"
              strokeWidth="1.4"
              vectorEffect="non-scaling-stroke"
              fill="none"
            />
          </svg>
          {r.candidates.map((a) => (
            <button
              key={a.id}
              style={{ left: x(a) + "%", top: y(a) + "%" }}
              aria-label={id(a.id) + " " + a.passed + " passed " + status(r, a)}
              aria-pressed={c === a}
              onMouseEnter={() => S(a.id)}
              onFocus={() => S(a.id)}
              onClick={() => inspect(a)}
              className={a === best ? "good" : a.eligible ? "" : "bad"}
            >
              {a === best ? "◆" : a.eligible ? "●" : "×"}
            </button>
          ))}
        </div>
      </div>
      <div className="row between chartKey">
        <small>
          <span>● Eligible</span>
          <span className="bad">× Rejected</span>
          <span className="good">◆ Selected</span>
          <span>– – Baseline</span>
        </small>
        <button onClick={() => inspect(c)}>
          {id(c.id)} · G{c.flags.length} · {c.passed}/{r.size} · {status(r, c)}{" "}
          ↗
        </button>
      </div>
      <details className="generation">
        <summary>Generation breakdown</summary>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Generation</th>
                <th>Policies</th>
                <th>Pass range</th>
                <th>Eligible</th>
                <th>Critical losses</th>
              </tr>
            </thead>
            <tbody>
              {generations.map((n) => {
                const set = r.candidates.filter((a) => a.flags.length === n),
                  scores = set.map((a) => a.passed);
                return (
                  <tr key={n}>
                    <td>
                      <button
                        onClick={() => {
                          G(String(n));
                          Q("");
                        }}
                      >
                        G{n} ↓
                      </button>
                    </td>
                    <td>{set.length}</td>
                    <td>
                      {Math.min(...scores)} – {Math.max(...scores)} of {r.size}
                    </td>
                    <td>{set.filter((a) => a.eligible).length}</td>
                    <td>
                      {set.reduce((sum, a) => sum + a.blockers.length, 0)}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </details>
      <h3>Candidate comparison</h3>
      <div className="row tools">
        <input
          type="search"
          aria-label="Find a candidate"
          placeholder="ID, flag or decision"
          value={q}
          onChange={(e) => Q(e.target.value)}
        />
        <select
          aria-label="Generation"
          value={g}
          onChange={(e) => G(e.target.value)}
        >
          <option value="">All generations</option>
          {generations.map((n) => (
            <option value={n} key={n}>
              G{n}
            </option>
          ))}
        </select>
      </div>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {[
                "Agent",
                "Parent",
                "Gen",
                "Mutation",
                "Passed",
                "Families",
                "Wins",
                "Lost",
                "Critical",
                "Predict ms",
                "Decision",
              ].map((v) => (
                <th key={v}>{v}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((a) => (
              <tr key={a.id}>
                <td>
                  <button onClick={() => inspect(a)}>{id(a.id)} ↗</button>
                </td>
                <td>{a.parent === null ? "—" : id(a.parent)}</td>
                <td>{a.flags.length}</td>
                <td>{title(mutant(r, a))}</td>
                <td>
                  {a.passed}/{r.size}
                </td>
                <td>{a.families.length}</td>
                <td>+{a.wins.length}</td>
                <td>−{a.losses.length}</td>
                <td>{a.blockers.length}</td>
                <td>{a.predict_ms.toFixed(3)}</td>
                <td className={!a.eligible ? "bad" : a === best ? "good" : ""}>
                  {status(r, a)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!rows.length && <p>No candidates match these filters.</p>}
      <details>
        <summary>Case evidence · development and reserved</summary>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {["Case", "Split", "Expected", "Baseline", "Selected"].map(
                  (x) => (
                    <th key={x}>{x}</th>
                  ),
                )}
              </tr>
            </thead>
            <tbody>
              {r.evidence.map((e) => (
                <tr key={e.name}>
                  <td>{e.name}</td>
                  <td>{e.reserved ? "Reserved" : "Development"}</td>
                  <td>{e.expected}</td>
                  <td>
                    {e.before}
                    {e.before === e.expected ? " ✓" : " ×"}
                  </td>
                  <td>
                    {e.after}
                    {e.after === e.expected ? " ✓" : " ×"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </>
  );
}
export function Genome({ run: r, inspect }: Panel) {
  const [index, I] = useState(r.selected),
    c = r.candidates[index],
    parent = r.candidates[c.parent ?? 0];
  const [flags, F] = useState(c.flags),
    match = r.candidates.find((a) => sameFlags(a, flags));
  return (
    <div className="grid">
      <div>
        <Mark />
        <h3>Configuration</h3>
        <label>
          Inspect version
          <select
            value={index}
            onChange={(e) => {
              I(+e.target.value);
              F(r.candidates[+e.target.value].flags);
            }}
          >
            {r.candidates.map((a) => (
              <option key={a.id} value={a.id}>
                {id(a.id)} / {status(r, a)}
              </option>
            ))}
          </select>
        </label>
        <p>
          {lineage(r, c)
            .map((a) => id(a.id))
            .join(" → ")}
        </p>
        <p>
          Toggle flags to look up a tested configuration in this run. A preview
          leaves the experiment unchanged.
        </p>
        <button onClick={() => F(parent.flags)}>Reset to parent</button>{" "}
        <button onClick={() => F(c.flags)}>Restore {id(index)}</button>
      </div>
      <div>
        {r.genes.map((f) => (
          <label className="gene" key={f}>
            <input
              type="checkbox"
              checked={flags.includes(f)}
              onChange={() =>
                F(
                  flags.includes(f)
                    ? flags.filter((x) => x !== f)
                    : [...flags, f],
                )
              }
            />
            <span>
              {title(f)} ·{" "}
              {parent.flags.includes(f)
                ? "Inherited"
                : c.flags.includes(f)
                  ? "Added"
                  : "Off in source"}
              <em>{descriptions[f]}</em>
            </span>
          </label>
        ))}
        <h3>Mutation preview</h3>
        <p aria-live="polite">
          {match
            ? id(match.id) +
              " · " +
              match.passed +
              "/" +
              r.size +
              " passed · " +
              delta(match.passed - c.passed) +
              " vs " +
              id(index) +
              " · " +
              status(r, match)
            : "Untested under this budget. Try a larger run in Experiments."}
        </p>
        {match && (
          <button className="solid" onClick={() => inspect(match)}>
            Inspect evidence ↗
          </button>
        )}
      </div>
    </div>
  );
}
export function Ledger({ run: r, inspect }: Panel) {
  const [q, Q] = useState(""),
    [severity, S] = useState(""),
    [sort, O] = useState("candidate");
  const losses = findLosses(r)
    .filter(
      ({ c, e }) =>
        (!severity || severity === (e.critical ? "critical" : "ordinary")) &&
        [e.name, e.family, id(c.id), mutant(r, c)]
          .join(" ")
          .toLowerCase()
          .includes(q.toLowerCase()),
    )
    .sort((a, b) =>
      sort === "case"
        ? a.e.name.localeCompare(b.e.name)
        : sort === "generation"
          ? a.c.flags.length - b.c.flags.length
          : a.c.id - b.c.id,
    );
  return (
    <>
      <p>
        Development cases that passed at baseline and failed after mutation.
        Each occurrence counts separately. Follow the first failing ancestor to
        distinguish new failures from inherited ones.
      </p>
      <div className="row tools">
        <input
          aria-label="Search losses"
          type="search"
          placeholder="Case, family, ID or flag"
          value={q}
          onChange={(e) => Q(e.target.value)}
        />
        <select
          aria-label="Severity"
          value={severity}
          onChange={(e) => S(e.target.value)}
        >
          <option value="">All severities</option>
          <option value="critical">Critical</option>
          <option value="ordinary">Ordinary</option>
        </select>
        <label>
          Sort by
          <select value={sort} onChange={(e) => O(e.target.value)}>
            {["candidate", "case", "generation"].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
      </div>
      {!losses.length ? (
        <p>No regressions match this view.</p>
      ) : (
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Case / family",
                  "Severity",
                  "Agent",
                  "Gen",
                  "Loss first seen on path",
                  "Baseline",
                  "Actual",
                  "Selected policy",
                ].map((t) => (
                  <th key={t}>{t}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {losses.map(({ c, e, i }) => (
                <tr key={c.id + e.name}>
                  <td>{e.name}</td>
                  <td className={e.critical ? "bad" : ""}>
                    {e.critical ? "Critical" : "Ordinary"}
                  </td>
                  <td>
                    <button onClick={() => inspect(c)}>{id(c.id)} ↗</button>
                  </td>
                  <td>{c.flags.length}</td>
                  <td>
                    {(() => {
                      const first = lineage(r, c).find(
                        (a) => a.answers[i] !== e.expected,
                      )!;
                      return (
                        <button onClick={() => inspect(first)}>
                          {id(first.id)} / {title(mutant(r, first))}
                        </button>
                      );
                    })()}
                  </td>
                  <td>{e.before}</td>
                  <td>{c.answers[i]}</td>
                  <td>{e.after === e.expected ? "Pass" : "Unresolved"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
export function Memory({ run: r, inspect }: Panel) {
  const [q, Q] = useState("");
  const groups = dev(r)
    .map((e, i) => ({
      e,
      bad: r.candidates.filter((a) => a.answers[i] !== e.expected),
      fixed: r.candidates.filter(
        (a) =>
          a.parent !== null &&
          a.answers[i] === e.expected &&
          r.candidates[a.parent].answers[i] !== e.expected,
      ),
    }))
    .filter(
      (x) =>
        x.bad.length &&
        [
          x.e.name,
          ...x.bad.map((a) => id(a.id)),
          ...x.fixed.map((a) => mutant(r, a)),
        ]
          .join(" ")
          .toLowerCase()
          .includes(q.toLowerCase()),
    );
  return (
    <>
      <p>
        Observed in this run only. Repairs are children that passed a case their
        parent failed.
      </p>
      <input
        type="search"
        aria-label="Filter failures"
        placeholder="Family, ID or repair"
        value={q}
        onChange={(e) => Q(e.target.value)}
      />
      {groups.map(({ e, bad, fixed }) => (
        <details key={e.name}>
          <summary>
            {e.name} · {bad.length} failures · first {id(bad[0].id)}
          </summary>
          <p>
            {e.inputs && JSON.stringify(e.inputs)} Expected {e.expected} ·
            Selected {e.after}
          </p>
          {["Failed versions", "Repairs"].map((label, i) => (
            <div key={label} className="row tools">
              <small>{label}</small>
              {(i ? fixed : bad).map((a) => (
                <button key={a.id} onClick={() => inspect(a)}>
                  {id(a.id)} / {title(mutant(r, a))}
                </button>
              ))}
              {i === 1 && !fixed.length && "None observed"}
            </div>
          ))}
        </details>
      ))}
      {!groups.length && <p>No matching failures.</p>}
    </>
  );
}
export function Winner({
  run: r,
  inspect,
  event,
}: Panel & { event: (msg: string) => void }) {
  const b = r.candidates[0],
    c = r.candidates[r.selected];
  function save(policy: boolean) {
    download(policy ? r.policy : r, r.task + (policy ? "-policy" : "-run"));
    event(
      "Requested " +
        (policy ? "policy" : "report") +
        " download for " +
        id(c.id),
    );
  }
  return (
    <>
      <div className="grid">
        <div>
          <small>
            {tasks[r.task]} / G{c.flags.length}
          </small>
          <h2>{c.id ? "Selected " + id(c.id) : "Baseline retained"}</h2>
          <p>
            {lineage(r, c)
              .map((a) => id(a.id))
              .join(" → ")}
          </p>
          {!c.id && <p>No eligible change outranked the baseline.</p>}
          {c.flags.map((f) => (
            <div className="line" key={f}>
              {title(f)}{" "}
              <b>
                {r.rollback[f] === null
                  ? "Untested"
                  : r.rollback[f] + " passes lost if removed"}
              </b>
            </div>
          ))}
          <p>
            Rollback compares tested subsets only. Flags require the same
            adapter.
          </p>
        </div>
        <div className="scope">
          <Orbit />
          <b>{id(c.id)}</b>
        </div>
      </div>
      <div className="line">
        Development{" "}
        <b>
          {b.passed} → {c.passed} / {r.size}
        </b>
      </div>
      <div className="line">
        Reserved{" "}
        <b>
          {r.reserved.baseline} → {r.reserved.selected} / {r.reserved.size}
        </b>
      </div>
      <div className="line">
        Complete development families <b>{c.families.join(", ") || "None"}</b>
      </div>
      <div className="line">
        Critical losses / Calls{" "}
        <b>
          {c.blockers.length} / {r.calls} of {r.budget}
        </b>
      </div>
      <p>
        These families have been inspected. Results do not establish
        generalization or an official score. Reproduce the search on Python{" "}
        {r.python}.
      </p>
      <pre>
        python3 evolve.py {r.task === "source" ? "--adapter workbench " : ""}
        --budget {r.budget}
        {r.scorer === "Exact match" ? "" : " --fi"}
      </pre>
      <div className="row">
        <button onClick={() => inspect(c)}>Inspect champion</button>
        <a className="solid" href="#/lab/evolution">
          Replay
        </a>
        <button onClick={() => save(false)}>Download report ↓</button>
        <button onClick={() => save(true)}>Export flags ↓</button>
      </div>
    </>
  );
}
