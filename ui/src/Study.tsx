import { ContractEvidence } from "./ContractEvidence";
import { useState } from "react";
import data from "./study.json";
import { download } from "./model";

const names: Record<string, string> = {
  control: "Original",
  basic: "Basic prompt",
  random: "Random",
  darwin: "DARWIN",
  no_memory: "Without memory",
  no_twins: "Without twins",
};
const ratio = (rows: typeof data.dev) =>
  rows.filter((x) => x.passed).length + "/" + rows.length;

function Inspect({ rows }: { rows: typeof data.dev }) {
  const [idx, setIndex] = useState(() =>
    Math.max(
      0,
      rows.findIndex((x) => !x.passed),
    ),
  );
  const r = rows[idx];
  const original = data.dev.find((x) => r.key.startsWith(x.key + "/"));
  return (
    <div className="inspect">
      <label>
        Case
        <select value={idx} onChange={(e) => setIndex(Number(e.target.value))}>
          {rows.map((x, i) => (
            <option key={x.key} value={i}>
              {x.passed ? "Pass" : "Miss"} · {x.key}
            </option>
          ))}
        </select>
      </label>
      {original && (
        <>
          <small>Original · expected {original.expected}</small>
          <code>{original.question}</code>
        </>
      )}
      <small>{original ? "Variation" : "Input"}</small>
      <code>{r.question}</code>
      <div className="grid">
        {[
          ["Expected", r.expected],
          ["Original policy", r.before],
          ["Candidate", r.after],
        ].map(([label, value]) => (
          <div key={label}>
            <small>{label}</small>
            <code className={value === r.expected ? "good" : "miss"}>
              {value}
            </code>
          </div>
        ))}
      </div>
      <p>
        {r.passed
          ? "Exact match."
          : r.before === r.expected
            ? "Regression. The original was correct."
            : "Both policies missed the expected answer."}
      </p>
    </div>
  );
}

export function Study() {
  const [tab, switchTab] = useState<"twins" | "dev" | "hold">("twins");
  const chosen = data.table.find((x) => x.arm === "darwin")!;
  const base = data.table[0];
  return (
    <section className="study" aria-label="Internal Qwen comparison">
      <div className="line">
        <span>Recorded · Qwen2.5 7B</span>
        <span>Internal study / 3 seeds</span>
      </div>
      <h3>Would you ship this change?</h3>
      <div className="grid">
        <article className="report">
          <small>Development</small>
          <h2>
            {base.dev} → {chosen.dev} / 18
          </h2>
        </article>
        <article className="report">
          <small>Reserved</small>
          <h2>
            {base.hold} → {chosen.hold} / 7
          </h2>
        </article>
        <article className="report">
          <small>Twin checks</small>
          <h2>{ratio(data.twins)}</h2>
        </article>
      </div>
      <p className="bad">
        <b>Release blocked.</b> The candidate fixed ten cases but broke one. It
        also missed a new required keyword in a twin.
      </p>
      <p>
        All three runs selected the same two changes. The model returned
        structured names and received an explicit rule for defaults. Inspect
        seed {data.seed} below.
      </p>
      <ContractEvidence />
      <div className="row tools">
        {(["twins", "dev", "hold"] as const).map((id, i) => (
          <button
            key={id}
            aria-pressed={tab === id}
            className={tab === id ? "solid" : ""}
            onClick={() => switchTab(id)}
          >
            {["Twins", "Development", "Reserved"][i]}
          </button>
        ))}
      </div>
      <Inspect key={tab} rows={data[tab]} />
      <details>
        <summary>Which change helped?</summary>
        <p>
          Removing one change at a time gave these results on the same 18
          development cases. Effects can overlap.
        </p>
        {data.attribution.map((x) => (
          <div className="line" key={x.removed}>
            <span>
              Without {x.removed} · {x.lost.length} lost / {x.recovered.length}{" "}
              restored
            </span>
            <strong>{x.score}/18</strong>
          </div>
        ))}
      </details>
      <details>
        <summary>Mutation history · {data.history.length} candidates</summary>
        {data.history.map((x, i) => (
          <article key={i}>
            <h4>
              {x.genes.join(" + ")} · {x.score}/{x.calls}
            </h4>
            <p>
              {x.reason} · {x.delta.tokens > 0 ? "+" : ""}
              {x.delta.tokens} tokens · {x.delta.ms} ms relative to the same
              original cases.
            </p>
            <p>
              Repaired · {x.wins.join(", ") || "None"}
              <br />
              Broken · {x.losses.join(", ") || "None"}
            </p>
            <small>Next hypothesis · {x.next_focus.join(" / ")}</small>
          </article>
        ))}
      </details>
      <details>
        <summary>Compare six strategies</summary>
        <p>
          Mean correct on development /18 and reserved /7. Calls include reused
          responses across all three seeds.
        </p>
        {data.table.map((x) => (
          <div className="line" key={x.arm}>
            <span>{names[x.arm]}</span>
            <strong>
              {x.dev} / {x.hold} · {x.calls} calls
            </strong>
          </div>
        ))}
        <p>
          Removing memory or twins did not change the selected score. Skipping
          twins hid the failed check. The official starter is unavailable.
        </p>
      </details>
      <details>
        <summary>Evaluation record</summary>
        <p>
          Future AGI Equals checked {data.total} local responses. This local
          replay trace covers evaluation and selection. It is independent of the
          competition.
        </p>
        <code>{data.trace}</code>
        <div className="row tools">
          <button onClick={() => download(data, "darwin-study.json")}>
            Save study ↓
          </button>
          <a
            className="link"
            href="https://github.com/debjit02-rgb/DARWIN/blob/main/BENCHMARK.md"
            target="_blank"
            rel="noreferrer"
          >
            Methods &amp; raw evidence ↗
          </a>
        </div>
      </details>
    </section>
  );
}
