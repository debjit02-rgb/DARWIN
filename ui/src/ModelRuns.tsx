import { Study } from "./Study";
import { useEffect, useState, useRef } from "react";
import example from "./qwen-example.json";
import { download } from "./model";

type Result = typeof example;
type Run = {
  id: string;
  created: string;
  status: string;
  config: { model: string };
  progress: { calls?: number; budget?: number; stage?: string };
  error: string | null;
  result?: Result | null;
  export_blockers?: string[];
};
type Health = { models: string[]; csrf: string; cloud?: boolean };
const pretty = (s: string) => s.replaceAll("_", " ");
const msg = (e: unknown) => (e instanceof Error ? e.message : "Request failed");

export function ModelRuns({ hosted, amplify = false }: { hosted: boolean; amplify?: boolean }) {
  const [sample, setSample] = useState(false);
  const [key, setKey] = useState(""),
    [health, setHealth] = useState<Health | null>(null),
    [history, setHistory] = useState<Run[]>([]),
    [model, setModel] = useState(""),
    [run, setRun] = useState<Run | null>(null),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [rounds, setRounds] = useState(1),
    [pairs, setPairs] = useState(1);
  const active = useRef(0);
  const budget =
    (health?.cloud ? 9 + 6 * rounds : 32 + 19 * rounds) + 4 * pairs;
  const pending = run?.status === "running" || run?.status === "queued";
  const r = run ? run.result : sample || health ? example : null;
  const selected = r?.candidates[r.selected];
  const guidance =
    selected?.policy.guidance?.trim() || "Original policy retained.";
  const lines = guidance.split(/\r?\n/);
  const numbered =
    lines.length > 1 &&
    lines.slice(1).every((line, i) => line.startsWith(i + 1 + ". "));
  async function api(path: string, body?: unknown, file?: string) {
    const res = await fetch("/api/" + path, {
      cache: "no-store",
      method: body ? "POST" : "GET",
      headers: {
        ...(key ? { Authorization: "Bearer " + key } : {}),
        ...(body
          ? {
              "Content-Type": "application/json",
              "X-CSRFToken": health?.csrf || "",
            }
          : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
      signal: AbortSignal.timeout(45000),
    });
    if (file && res.ok) {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(await res.blob());
      a.download = file;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 3000);
      return;
    }
    const data = await res.json().catch(() => null);
    if (!res.ok || !data)
      throw Error(
        data?.error ||
          "Workspace unavailable. Start the Django API and check PostgreSQL.",
      );
    return data;
  }
  async function connect() {
    setBusy(true);
    setError("");
    try {
      const h: Health = await api("health");
      const items: Run[] = (await api("runs")).runs;
      setHistory(items);
      setModel(h.models[0] || "");
      setHealth(h);
      const job = items.find(
        (x) => x.status === "queued" || x.status === "running",
      );
      if (job && !run) void select(job.id);
    } catch (e) {
      setError(msg(e));
    } finally {
      setBusy(false);
    }
  }
  async function select(id: string) {
    const n = ++active.current;
    setError("");
    if (!id) {
      setRun(null);
      return;
    }
    try {
      const data = await api("runs/" + id);
      if (n === active.current) setRun(data);
    } catch (e) {
      if (n === active.current) setError(msg(e));
    }
  }
  useEffect(() => {
    if (!pending || !run || error) return;
    const timer = setTimeout(() => void select(run.id), 1800);
    return () => clearTimeout(timer);
  }, [run, error]);
  async function start() {
    setBusy(true);
    setError("");
    active.current++;
    try {
      const data = await api("runs", {
        model,
        rounds,
        pairs,
        budget,
        scorer: "exact",
      });
      setHistory([data, ...history]);
      setRun(data);
    } catch (e) {
      setError(msg(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="brain">
      <p>
        Which Python arguments must a caller supply? Compare a model’s answers
        before and after optimization.
      </p>
      {health && (
        <small className="connection" role="status">
          Connected · PostgreSQL / {health.cloud ? "Hosted" : "Local"}
        </small>
      )}
      {amplify ? (
        <a className="link" href="https://darwin-agent-lab.onrender.com/#/lab/models"
           target="_blank" rel="noopener noreferrer">Private workspace on Render ↗</a>
      ) : !health ? (
        <details className="access">
          <summary>
            {hosted ? "Private workspace access" : "Connect a local workspace"}
          </summary>
          <form
            className="row tools"
            onSubmit={(e) => {
              e.preventDefault();
              void connect();
            }}
          >
            {hosted && (
              <label>
                Private workspace key
                <input
                  type="password"
                  value={key}
                  required
                  autoComplete="off"
                  onChange={(e) => setKey(e.target.value)}
                />
              </label>
            )}
            <button disabled={busy} className="solid">
              {busy
                ? "Connecting…"
                : hosted
                  ? "Unlock workspace"
                  : "Connect to Django"}
            </button>
            <a className="link" href="#/lab/experiments">
              Public experiments ↗
            </a>
          </form>
        </details>
      ) : (
        <>
          <div className="row tools">
            <label>
              Model
              <select value={model} onChange={(e) => setModel(e.target.value)}>
                {health.models.length ? (
                  health.models.map((m) => <option key={m}>{m}</option>)
                ) : (
                  <option value="">No model available</option>
                )}
              </select>
            </label>
            <label>
              Rounds
              <select
                value={rounds}
                onChange={(e) => setRounds(+e.target.value)}
              >
                {[1, 2, 3, 5].map((i) => (
                  <option key={i}>{i}</option>
                ))}
              </select>
            </label>
            <label>
              Twin pairs
              <select value={pairs} onChange={(e) => setPairs(+e.target.value)}>
                {(health?.cloud ? [0, 1, 2, 3] : [0, 1, 2, 3, 6]).map((i) => (
                  <option key={i}>{i}</option>
                ))}
              </select>
            </label>
            <button
              className="solid"
              disabled={
                busy ||
                pending ||
                !model ||
                history.some(
                  (x) =>
                    x.id !== run?.id &&
                    ["queued", "running"].includes(x.status),
                )
              }
              onClick={start}
            >
              Run · ≤ {budget} calls
            </button>
            <button onClick={connect} disabled={busy}>
              {busy ? "Refreshing…" : "Refresh"}
            </button>
          </div>
          {health.cloud && (
            <details>
              <summary>Private backup</summary>
              <p>Includes all saved runs and failure history. Keep the current workspace key separately. You need it to restore this file after key rotation.</p>
              <button disabled={busy || pending} onClick={() =>
                api("snapshot", {}, "darwin.snapshot.fernet").catch(e => setError(msg(e)))}>
                Download encrypted backup
              </button>
            </details>
          )}
          {health.cloud && (
            <p>
              Hosted trial · 5 development and 2 reserved cases. Requests send
              bundled Python signatures and model outputs to Google Gemini. Free
              limits apply. Allow about 4 minutes for 19 calls.
            </p>
          )}
          {!model && (
            <p>
              {hosted
                ? "Hosted inference is not configured."
                : "Start Ollama with a supported Qwen model, then refresh."}
            </p>
          )}
          <div className="row tools">
            <label>
              Run history
              <select
                value={run?.id || ""}
                onChange={(e) => void select(e.target.value)}
              >
                <option value="">Recorded Qwen trial</option>
                {history.map((x) => (
                  <option key={x.id} value={x.id}>
                    {new Date(x.created).toLocaleString()} · {x.config.model}
                  </option>
                ))}
              </select>
            </label>
            <button
              disabled={busy}
              onClick={() => {
                active.current++;
                setRun(null);
                setHealth(null);
                setKey("");
                setHistory([]);
                setError("");
              }}
            >
              Disconnect
            </button>
          </div>
        </>
      )}
      {error && (
        <p role="alert" className="bad">
          {error} {run && <button onClick={() => select(run.id)}>Retry</button>}
        </p>
      )}
      {!health && (
        <>
          <Study />
          <button aria-expanded={sample} onClick={() => setSample(!sample)}>
            {sample ? "Hide" : "Show"} earlier Qwen3 trial
          </button>
        </>
      )}
      {pending && (
        <progress
          aria-label="Model requests"
          value={run?.progress.calls || 0}
          max={run?.progress.budget || budget}
        />
      )}
      {(run || r) &&
        (run ? (
          <div className="line" role="status">
            <span>
              {run.config.model} / {run.status}
            </span>
            <strong>
              {run.error ||
                (pending
                  ? run.progress.stage
                    ? pretty(run.progress.stage) +
                      " · " +
                      run.progress.calls +
                      " / " +
                      run.progress.budget
                    : "Waiting for worker"
                  : run.result?.calls + " calls")}
            </strong>
          </div>
        ) : (
          <div className="line">
            <span>Recorded · Qwen3 0.6B · CPU</span>
            <strong>Local exercise / 19 calls</strong>
          </div>
        ))}
      {r && selected && (
        <>
          <div className="grid">
            <article className="report">
              <small>Development</small>
              <h2>
                {r.candidates[0].passed} → {selected.passed} / {selected.total}
              </h2>
            </article>
            <article className="report">
              <small>Reserved</small>
              <h2>
                {r.reserved.baseline} → {r.reserved.selected} /{" "}
                {r.reserved.total}
              </h2>
            </article>
            <article className="report">
              <small>Twin groups passed</small>
              <h2>
                {r.stress?.selected ?? 0} / {r.stress?.pairs ?? 0}
              </h2>
            </article>
          </div>
          <h3>Selected instructions · V{r.selected}</h3>
          {numbered ? (
            <>
              <p>{lines[0]}</p>
              <ol>
                {lines.slice(1).map((step, i) => (
                  <li key={i}>{step.slice(step.indexOf(" ") + 1)}</li>
                ))}
              </ol>
            </>
          ) : (
            <p style={{ whiteSpace: "pre-line" }}>{guidance}</p>
          )}
          {(run?.export_blockers ?? example.export_blockers).map((reason) => (
            <p className="bad" key={reason}>
              Release blocked · {reason}
            </p>
          ))}
          {r.stress?.evidence?.map((pair) => (
            <details className="probe" key={pair.source}>
              <summary>
                {pair.source} · {pair.selected.passed ? "Passed" : "Failed"}{" "}
                twin group
              </summary>
              {pair.selected.twins.map((item, i) => (
                <div key={item.key}>
                  <code>{item.question}</code>
                  <p>
                    Expected · {item.expected}
                    <br />
                    Original · {pair.baseline.twins[i].actual}
                    <br />
                    Selected · {item.actual}
                  </p>
                </div>
              ))}
            </details>
          ))}
          {r.candidates.map((c) => (
            <details key={c.id}>
              <summary>
                V{c.id} · {c.passed}/{c.total} correct · {c.losses.length}{" "}
                regressions
              </summary>
              {c.evidence.map((e) => (
                <div className="line" key={e.key}>
                  <span>
                    {e.key}
                    <br />
                    Expected · {e.expected}
                  </span>
                  <strong className={e.passed ? "good" : "bad"}>
                    {e.actual}
                  </strong>
                </div>
              ))}
            </details>
          ))}
          <div className="row tools">
            <button onClick={() => download(r, "model-run.json")}>
              Save evidence ↓
            </button>
            {run && (
              <button
                onClick={() =>
                  api(
                    "runs/" + run.id + "/policy",
                    undefined,
                    "policy.json",
                  ).catch((e) => setError(msg(e)))
                }
              >
                Policy ↓
              </button>
            )}
            {run && run.export_blockers?.length === 0 && (
              <button
                onClick={() =>
                  api(
                    "runs/" + run.id + "/agent.zip",
                    undefined,
                    "agent.zip",
                  ).catch((e) => setError(msg(e)))
                }
              >
                Export agent ↓
              </button>
            )}
          </div>
        </>
      )}
    </section>
  );
}
