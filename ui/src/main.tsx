import { ModelRuns } from "./ModelRuns";
import { useState, useEffect, useLayoutEffect, useRef, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import {
  type Demo,
  type Run,
  type Candidate,
  type Task,
  api,
  tasks,
  id,
  title,
  status,
} from "./model.ts";
import { Mark } from "./Orbit";
import { Engine, Twins, Autopsy } from "./Experiments";
import { Lineage, Extinction } from "./Lineage";
import { Genome, Summary, Ledger, Memory, Winner } from "./Analysis";
import { Landing, Tour, Docs } from "./Landing";
import "./style.css";
import { Judge, Efficiency, EvidenceCentre } from "./Judge";
import "./judge.css";

const { runs, demo } = JSON.parse(
  document.getElementById("recordings")!.textContent!,
) as { runs: Run[]; demo: Demo };
const amplify = document.documentElement.dataset.runtime === "amplify";
const hosted =
  location.protocol === "https:" &&
  (amplify || document.documentElement.dataset.runtime === "render");
const loopback =
  location.protocol === "http:" && location.hostname === "127.0.0.1";
const online = hosted || loopback;
const liveLabel = amplify ? "Vercel" : hosted ? "Render" : "Local";
const pages: Record<string, string> = {
  overview: "Overview",
  experiments: "Experiments",
  models: "Model runs",
  genome: "Agent genome",
  evolution: "Evolution engine",
  "twin-test": "Twin Test",
  lineage: "Lineage",
  extinction: "Extinction chamber",
  autopsy: "Autopsy",
  regressions: "Regression ledger",
  memory: "Failure memory",
  champion: "Champion",
  settings: "Developer settings",
  efficiency: "Optimization efficiency",
  evidence: "Future AGI evidence",
};
const groups = {
  Overview: ["overview", "champion", "settings"],
  Experiments: ["experiments", "genome", "evolution", "twin-test"],
  Analysis: ["lineage", "extinction", "autopsy", "regressions", "memory"],
  "Research & Evidence": ["models", "efficiency", "evidence"],
};
const entries = Object.entries(pages);
function Dialog({
  close,
  children,
  label,
}: {
  close: () => void;
  children: ReactNode;
  label: string;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current!;
    d.showModal();
    d.querySelector("input")?.focus();
    return () => d.close();
  }, []);
  return (
    <dialog
      ref={ref}
      aria-label={label}
      onCancel={close}
      onClick={(e) => {
        if (e.target === e.currentTarget) close();
      }}
    >
      <div>
        <div className="row between">
          <small>{label}</small>
          <button onClick={close}>Close ×</button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
function Setup({
  history,
  index,
  pick,
  add,
  busy,
  setBusy,
  error,
  setError,
}: {
  history: Run[];
  index: number;
  pick: (n: number) => void;
  add: (r: Run) => void;
  busy: boolean;
  setBusy: (v: boolean) => void;
  error: string;
  setError: (s: string) => void;
}) {
  const r = history[index];
  const [task, T] = useState<Task>(r.task),
    [budget, B] = useState(r.budget),
    [fi, F] = useState(false);
  const replay = runs.findIndex((a) => a.task === task && a.budget === budget);
  function openRecording() {
    if (replay < 0) return;
    setError("");
    pick(replay);
  }
  async function submit() {
    setError("");
    if (!online) {
      openRecording();
      return;
    }
    setBusy(true);
    try {
      add(await api(task, budget, fi));
    } catch (e) {
      setError(
        e instanceof Error && !(e instanceof TypeError)
          ? e.message
          : "Couldn’t reach the lab. Check your connection or open the saved run.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <p>
        {hosted
          ? `These deterministic experiments run on ${liveLabel} without a model or API key. See Model runs for recorded Qwen results.`
          : online
            ? "Runs use the bundled deterministic adapters. No hosted calls."
            : "Offline edition. Choose a recorded run or start python3 workbench.py for fresh evaluations."}
      </p>
      <form
        onChange={() => setError("")}
        onSubmit={(e) => {
          e.preventDefault();
          void submit();
        }}
      >
        <fieldset className="row tools" disabled={busy}>
          <label>
            Task
            <select value={task} onChange={(e) => T(e.target.value as Task)}>
              {Object.entries(tasks).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>
          <label>
            Prediction limit
            <select value={budget} onChange={(e) => B(+e.target.value)}>
              {[64, 128, 256].map((n) => (
                <option key={n}>{n}</option>
              ))}
            </select>
          </label>
          <label>
            Scorer
            <select value={Number(fi)} onChange={(e) => F(!!+e.target.value)}>
              <option value="0">Exact match</option>
              {loopback && <option value="1">Future AGI Equals</option>}
            </select>
          </label>
          <button className="solid">
            {busy
              ? "Evaluating…"
              : online
                ? "Run experiment →"
                : "Load recording →"}
          </button>
        </fieldset>
      </form>
      {error && (
        <p role="alert" className="bad">
          {error}
          {fi && " You can also retry with Exact match."}
          {replay >= 0 && (
            <button className="solid openRecording" type="button" onClick={openRecording}>
              Open recording · {tasks[task]} / {budget}
            </button>
          )}
        </p>
      )}
      <h3>Run history</h3>
      <p>
        Six packaged runs plus new results until reload. All times use your
        browser’s time zone.
      </p>
      {history.map((a, i) => (
        <button
          className="step"
          key={i}
          aria-pressed={i === index}
          onClick={() => { setError(""); pick(i); }}
        >
          <span className="runOrigin">{i < runs.length ? "Replay" : liveLabel}</span>
          {tasks[a.task]} / {a.budget} · {a.scorer} ·{" "}
          {new Date(a.started).toLocaleTimeString()}
          <span>{id(a.selected)} ↗</span>
        </button>
      ))}
    </>
  );
}
function Activity({ r, log }: { r: Run; log: string[] }) {
  return (
    <details>
      <summary>Run activity / {new Date(r.started).toLocaleString()}</summary>
      <p>
        {r.elapsed_ms.toFixed(2)} ms elapsed · Python {r.python} · {r.scorer}
      </p>
      {r.candidates.map((c) => (
        <div className="line" key={c.id}>
          {id(c.id)} · {c.flags.map(title).join(" + ") || "Baseline"}
          <span>
            {c.passed}/{r.size} · {status(r, c)}
          </span>
        </div>
      ))}
      <p>
        Reserved comparison completed after selection. {r.calls} calls used.{" "}
        {r.budget - r.calls} remaining.{" "}
        {r.budget - r.calls < r.size
          ? "Insufficient allowance for another complete development pass."
          : "No further unique eligible expansions."}
      </p>
      {log.map((s, i) => (
        <p key={i}>{s}</p>
      ))}
    </details>
  );
}
function Lab({
  page,
  history,
  index,
  pick,
  add,
  inspect,
}: {
  page: string;
  history: Run[];
  index: number;
  pick: (n: number) => void;
  add: (r: Run) => void;
  inspect: (c: Candidate) => void;
}) {
  const r = history[index],
    props = { run: r, inspect };
  const [menu, M] = useState(false),
    [collapse, C] = useState(false),
    [palette, P] = useState(false),
    [q, Q] = useState(""),
    [choice, S] = useState(-1),
    [busy, B] = useState(false),
    [error, E] = useState(""),
    [logs, L] = useState<Record<number, string[]>>({});
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        P((v) => !v);
      }
      if (e.key === "Escape") M(false);
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, []);
  useEffect(() => {
    M(false);
    P(false);
    Q("");
  }, [page]);
  useEffect(() => S(-1), [index]);
  const current =
    r.candidates[choice] ??
    r.candidates.find((c) => !c.eligible) ??
    r.candidates[r.selected];
  const nav = entries.map(([k, v], i) => (
    <a
      key={k}
      title={v}
      aria-label={v}
      aria-current={page === k ? "page" : undefined}
      href={"#/lab/" + k}
      onClick={() => {
        M(false);
        P(false);
      }}
    >
      <span>{String(i + 1).padStart(2, "0")}</span>
      <b>{v}</b>
    </a>
  ));
  const twin = page === "twin-test";
  const research = groups["Research & Evidence"].includes(page);
  return (
    <div
      className={
        "lab " + (collapse ? "collapsed " : "") + (menu ? "shown" : "")
      }
    >
      <aside>
        <a href="#overview" className="brand" aria-label="DARWIN home">
          <Mark />
          <b>DARWIN</b>
        </a>
        <nav aria-label="Laboratory">
          <a href="#/judge" aria-label="Judge Mode"><span>▶</span><b>Judge Mode</b></a>
          {Object.entries(groups).map(([group, ids]) => (
            <section key={group}><small>{group}</small>
              {ids.map(id => nav[entries.findIndex(([key]) => key === id)])}
            </section>
          ))}
        </nav>
        <button
          className="collapse"
          onClick={() => C(!collapse)}
          aria-label="Toggle sidebar"
        >
          {collapse ? "→" : "← Collapse"}
        </button>
      </aside>
      <div className="workspace">
        <header className="row">
          <button
            className="labMenu"
            aria-expanded={menu}
            onClick={() => M(!menu)}
          >
            Menu {menu ? "−" : "+"}
          </button>
          <a href="#/lab/experiments">
            {research ? "Experiments" : twin ? "Synthetic twins" : tasks[r.task] + " / " + r.budget} ↗
          </a>
          <small>
            {page === "evidence" ? "Recorded controls" : research ? "Recorded evidence" : busy
              ? hosted
                ? `Running on ${liveLabel}`
                : "Running locally"
              : twin
                ? "Recorded / darwin.py"
                : (index < runs.length ? "Recorded" : liveLabel) +
                  " · G" +
                  r.policy.flags.length +
                  " · " +
                  r.scorer}
          </small>
          <button onClick={() => P(true)} aria-label="Command palette">
            ⌘ K
          </button>
        </header>
        <div className="content" key={page + "-" + index}>
          <div className="row between">
            <h1>{pages[page]}</h1>
            {page === "overview" && (
              <a className="solid" href="#/lab/experiments">
                Experiments ↗
              </a>
            )}
          </div>
          {page === "overview" && (
            <>
              <p>Deterministic experiment · Internal demo. For recorded Qwen scores, open <a href="#/lab/models">Model runs ↗</a>.</p>
              <Summary {...props} />
              <Activity r={r} log={logs[index] ?? []} />
            </>
          )}
          {page === "evidence" && <EvidenceCentre />}
          {page === "efficiency" && <Efficiency />}
          {page === "models" && <ModelRuns hosted={hosted} amplify={amplify}/>}
          {page === "experiments" && (
            <Setup
              {...{
                history,
                index,
                pick,
                add,
                busy,
                setBusy: B,
                error,
                setError: E,
              }}
            />
          )}
          {page === "genome" && <Genome {...props} />}
          {page === "evolution" && (
            <div className="dark inset">
              <Engine {...props} />
            </div>
          )}
          {twin && (
            <>
              <p>
                Independent seven-case approval demonstration. This view always
                uses darwin.py.
              </p>
              <Twins demo={demo} />
            </>
          )}
          {page === "lineage" && <Lineage run={r} select={inspect} />}
          {page === "extinction" && (
            <div className="dark inset">
              <Extinction {...props} />
            </div>
          )}
          {page === "autopsy" && (
            <>
              <select
                aria-label="Inspect candidate"
                value={current.id}
                onChange={(e) => S(+e.target.value)}
              >
                {r.candidates.map((c) => (
                  <option key={c.id} value={c.id}>
                    {id(c.id)} / {status(r, c)}
                  </option>
                ))}
              </select>
              <Autopsy run={r} c={current} />
            </>
          )}
          {page === "regressions" && <Ledger {...props} />}
          {page === "memory" && <Memory {...props} />}
          {page === "champion" && (
            <Winner
              {...props}
              event={(msg) =>
                L((old) => ({
                  ...old,
                  [index]: [
                    ...(old[index] ?? []),
                    new Date().toLocaleTimeString() + " " + msg,
                  ],
                }))
              }
            />
          )}
          {page === "settings" && (
            <>
              <p>
                {hosted
                  ? `${liveLabel} workbench`
                  : online
                    ? "Loopback workbench"
                    : "Offline recordings"}{" "}
                · {r.scorer} · Python {r.python}
              </p>
              <button onClick={() => C(!collapse)}>
                Toggle desktop sidebar
              </button>
              {amplify && <p><a className="link" href="https://darwin-agent-lab.onrender.com/#/lab/models" target="_blank" rel="noopener noreferrer">Private workspace on Render ↗</a></p>}
              <p>Suite identifier</p>
              <pre>{r.suite_hash}</pre>
              <p>
                Adjust the prediction limit and scoring method in{" "}
                <a className="link" href="#/lab/experiments">
                  Experiments
                </a>
                . The interface follows your system motion preference.
              </p>
              <a className="solid" href="#/documentation">
                Setup guide ↗
              </a>
              {loopback && <a href="/classic"> Classic workbench ↗</a>}
            </>
          )}
          <div className="line tail">
            <a href="#overview">← DARWIN</a>
            <a href="#/methodology">Unofficial results · Methodology ↗</a>
          </div>
        </div>
      </div>
      {palette && (
        <Dialog label="Command palette" close={() => P(false)}>
          <input
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                const found = entries.find(([, v]) =>
                  v.toLowerCase().includes(q.toLowerCase()),
                );
                if (found) {
                  location.hash = "/lab/" + found[0];
                  P(false);
                }
              }
            }}
            placeholder="Find a workspace"
            aria-label="Find a workspace"
            value={q}
            onChange={(e) => Q(e.target.value)}
          />
          <nav>
            {nav.filter((_, i) =>
              entries[i][1].toLowerCase().includes(q.toLowerCase()),
            )}
          </nav>
          {!entries.some(([, s]) =>
            s.toLowerCase().includes(q.toLowerCase()),
          ) && <p>No matching workspace.</p>}
        </Dialog>
      )}
    </div>
  );
}
function App() {
  const [hash, H] = useState(location.hash),
    [history, R] = useState(runs),
    [index, I] = useState(0),
    [modal, D] = useState<{ run: Run; c: Candidate } | null>(null);
  const lab = hash.startsWith("#/lab"),
    page = hash.split("/")[2] || "overview";
  useEffect(() => {
    const change = () => {
      H(location.hash);
      D(null);
    };
    window.addEventListener("hashchange", change);
    document.getElementById("boot")?.remove();
    return () => window.removeEventListener("hashchange", change);
  }, []);
  const previousHash = useRef<string | null>(null);
  useLayoutEffect(() => {
    document.title =
      "DARWIN / " +
      (lab
        ? pages[page] || "Lab"
        : hash === "#/judge" ? "Judge Mode" : hash === "#/demo"
          ? "Synthetic replay"
          : "Agent evolution system");
    if (hash.startsWith("#/")) window.scrollTo({ top: 0, behavior: "instant" });
    // Leave same-page links and history restoration to the browser.
    else if (previousHash.current === null || previousHash.current.startsWith("#/"))
      document.getElementById(hash.slice(1) || "overview")?.scrollIntoView({behavior:"instant"});
    previousHash.current = hash;
  }, [hash]);
  function pick(n: number) {
    I(n);
    location.hash = "/lab";
  }
  return (
    <>
      {lab ? (
        <Lab
          page={Object.hasOwn(pages, page) ? page : "overview"}
          history={history}
          index={index}
          pick={pick}
          add={(r) => {
            R((prev) => [...prev, r]);
            pick(history.length);
          }}
          inspect={(c) => D({ run: history[index], c })}
        />
      ) : hash === "#/judge" ? <Judge /> : hash === "#/demo" ? (
        <Tour demo={demo} />
      ) : ["#/documentation", "#/methodology"].includes(hash) ? (
        <Docs method={hash === "#/methodology"} />
      ) : (
        <Landing runs={runs} onRun={I} />
      )}
      {modal && (
        <Dialog label="Evolutionary autopsy" close={() => D(null)}>
          <Autopsy {...modal} />
        </Dialog>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
