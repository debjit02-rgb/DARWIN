import { useEffect, useRef, useState } from "react";
import {
  type Demo,
  type Run,
  type Candidate,
  title,
  download,
  pad,
  id,
  lineage,
  status,
} from "./model.ts";
import { Mark, Orbit } from "./Orbit";
import { Engine, Twins } from "./Experiments";
import { Lineage, Extinction, tree } from "./Lineage";
export const repo = "https://github.com/debjit02-rgb/DARWIN";
const blindReport = repo + "/blob/a33cc745cbbba4b4680afe8b93e303c1e8301d8c/docs/evaluation-v4/README.md";
const sections = [
  "overview",
  "problem",
  "evolution",
  "twin",
  "laboratory",
  "extinction",
  "research",
];
function LaunchIcon() {
  return <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
    <path d="M3 13 13 3M4 3h9v9" fill="none" stroke="currentColor" strokeWidth="1.5" />
  </svg>;
}
function Navigation() {
  const [menu, M] = useState(false),
    [active, A] = useState("overview");
  useEffect(() => {
    const sectionsOnPage = sections.map((s) => document.getElementById(s)!);
    let positions: number[] = [];
    let current = -1;
    function check() {
      const marker = window.scrollY + window.innerHeight * 0.4;
      let index = 0;
      while (index + 1 < positions.length && positions[index + 1] <= marker)
        index++;
      if (index !== current) {
        current = index;
        A(sections[index]);
      }
    }
    function measure() {
      const y = window.scrollY;
      positions = sectionsOnPage.map(
        (el) => el.getBoundingClientRect().top + y,
      );
      check();
    }
    const observer = new ResizeObserver(measure);
    sectionsOnPage.forEach((el) => observer.observe(el));
    window.addEventListener("scroll", check, { passive: true });
    window.addEventListener("resize", measure);
    return () => {
      observer.disconnect();
      window.removeEventListener("scroll", check);
      window.removeEventListener("resize", measure);
    };
  }, []);
  return (
    <nav
      className={"float " + (menu ? "expanded" : "")}
      aria-label="Primary"
      onKeyDown={(e) => {
        if (e.key === "Escape") M(false);
      }}
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) M(false);
      }}
    >
      <div className="bar">
        <a href="#overview" className="brand" onClick={() => M(false)}>
          <Mark />
          DARWIN
        </a>
        <a className="mobileLab" href="#/lab">Open lab <LaunchIcon /></a>
        <button className="menu" aria-expanded={menu} onClick={() => M(!menu)}>
          Menu <b>{menu ? "−" : "+"}</b>
        </button>
      </div>
      <div className="navlinks" onClick={() => M(false)}>
        {["overview", "evolution", "twin", "laboratory", "research"].map(
          (s) => (
            <a
              key={s}
              href={"#" + s}
              aria-current={
                active === s ||
                (active === "problem" && s === "overview") ||
                (active === "extinction" && s === "laboratory")
                  ? "location"
                  : undefined
              }
            >
              {s === "twin" ? "Twin Test" : s === "laboratory" ? "Lineage" : title(s)}
            </a>
          ),
        )}
        <a href={repo} target="_blank" rel="noreferrer">
          GitHub
        </a>
        <a className="spot" href="#/lab">
          Open lab <LaunchIcon />
        </a>
      </div>
    </nav>
  );
}
function Reveal({ lines }: { lines: string[] }) {
  const el = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    const node = el.current;
    if (!node || !("IntersectionObserver" in window) ||
        matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return;
      node.classList.add("inView");
      observer.disconnect();
    }, { rootMargin: "0px 0px -4% 0px" });
    observer.observe(node);
    return () => observer.disconnect();
  }, []);
  let index = 0;
  return <span ref={el} className="typeReveal">
    <span className="spokenTitle">{lines.join(" ")}</span>
    <span aria-hidden="true">
      {lines.map((line, i) => <span key={line}>
        {i > 0 && <br />}
        {line.split(" ").map((word, j) =>
          <span key={j}>{j > 0 && " "}<span className="typeWord"
            style={{animationDelay: (index++ * 39) + "ms"}}>
            {word}
          </span></span>)}
      </span>)}
    </span>
  </span>;
}
// The cover uses the same parent links and selected policy as the full inspector.
function Hero({ run, inspect }: { run: Run; inspect: (c: Candidate) => void }) {
  const best = run.candidates[run.selected];
  const path = new Set(lineage(run, best).map(c => c.id));
  const layout = tree(run);
  const depth = Math.max(...run.candidates.map(c => c.flags.length));
  const [focus, setFocus] = useState(best);
  const x = (c: Candidate) => 40 + c.flags.length * 610 / depth;
  const y = (c: Candidate) => 18 + layout.y[c.id] * 274 / layout.height;
  return (
    <section id="overview" className="cover">
      <h1 aria-label="DARWIN">
        <svg viewBox="0 0 1200 190" aria-hidden="true">
          <text x="-16" y="181" textLength="1006" lengthAdjust="spacingAndGlyphs">DARWIN</text>
          <g className="sun">
            {Array.from({length: 32}, (_, i) =>
              <path key={i} d="M1104 2v70" transform={`rotate(${i * 11.25} 1104 95)`} />)}
          </g>
        </svg>
      </h1>
      <div className="spread">
        <div className="opening">
          <small>Track 03 &nbsp; / &nbsp; Beat Our Agent</small>
          <h2>Intelligence under<br/><em>natural selection.</em></h2>
          <p>DARWIN tests new versions of an AI agent against the original. If a change breaks a critical case, DARWIN rejects it.</p>
          <div className="cta">
            <a className="watch" href="#/demo">
              <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">
                <path fill="currentColor" d="M3 1 15 8 3 15Z" />
              </svg>
              Watch demo <time dateTime="PT90S">90s</time>
            </a>
            <a href="#research">View evidence ↓</a>
          </div>
        </div>
        <figure className="plate">
          <figcaption><small>Fig. 01 / Agent lineage</small><small>Synthetic run</small></figcaption>
          <div className="branches">
            <svg viewBox="0 0 700 310" preserveAspectRatio="none" aria-hidden="true">
              {Array.from({length: depth + 1}, (_, i) =>
                <path key={i} d={`M${40 + i * 610 / depth} 0v310`} stroke="#24231f33" strokeDasharray="2 5" />)}
              {layout.edges.map(([from,to]) => {
                const a = run.candidates[from], b = run.candidates[to];
                const mid = (x(a) + x(b)) / 2;
                return <g key={to} className={path.has(to) ? "chosen" : b.eligible ? "viable" : "lost"}>
                  {Array.from({length: 17}, (_, i) =>
                    <path key={i} pathLength="1" d={`M${x(a)} ${y(a)} C${mid + 5*(i-8)} ${y(a)+i-8} ${mid - 3*(i-8)} ${y(b)+i-8} ${x(b)} ${y(b)}`}
                      style={{animationDelay: (b.flags.length - 1) * 210 + "ms"}} />)}
                </g>
              })}
            </svg>
            {run.candidates.map(c =>
              <button key={c.id} data-current={focus.id === c.id} className={path.has(c.id) ? "chosen" : c.eligible ? "viable" : "lost"}
                style={{left: x(c)/7 + "%", top: y(c)/3.1 + "%"}}
                aria-label={`Inspect ${id(c.id)}, ${c.passed} of ${run.size} development cases, ${status(run,c)}`}
                onFocus={() => setFocus(c)} onMouseEnter={() => setFocus(c)} onClick={() => inspect(c)}>
                <span>{id(c.id)}</span>
              </button>)}
          </div>
          <div className="legend">
            <span>Selected path</span><span>Eligible</span><span>Rejected</span>
          </div>
          <button className="readPolicy" onClick={() => inspect(focus)}>
            <span>Inspect {id(focus.id)} · {focus.eligible ? status(run,focus) : "Rejected"}</span>
            <span>{focus.passed}/{run.size} passed ↗</span>
          </button>
        </figure>
      </div>
      <div className="folio">
        <a href="#problem">↓ Explore the tests</a>
        <a href={blindReport} target="_blank" rel="noreferrer">Qwen V4 blind test ↗</a>
        <button onClick={() => inspect(best)}>Held-out cases · Synthetic &nbsp; {run.reserved.baseline}/{run.reserved.size} → {run.reserved.selected}/{run.reserved.size} ↗</button>
      </div>
    </section>
  );
}
function Problem({ demo: d }: { demo: Demo }) {
  const [i, I] = useState(1),
    policies = ["baseline", "drops_veto", d.selected],
    k = policies[i],
    score = d.results[k];
  return (
    <section className="block grid problem" id="problem">
      <div>
        <small>01 / Synthetic release policy</small>
        <h2><Reveal lines={["Same score. Different risk."]} /></h2>
        <p>
          A release needs two people to approve it and all checks to pass. See how a fix for duplicate votes can break the second rule.
        </p>
        <div className="stat" key={k}>
          {score.passed}
          <span>/{score.total}</span>
        </div>
        <small>
          Cases passed · {score.critical_losses.length} critical{" "}
          {score.critical_losses.length === 1 ? "loss" : "losses"}
        </small>
      </div>
      <div className="receipt">
        <small>Compare policies / 07 cases</small>
        <div className="row tools">
          {policies.map((p, j) => (
            <button key={p} aria-pressed={i === j} onClick={() => I(j)}>
              {p === d.selected ? "Selected" : title(p)}
            </button>
          ))}
        </div>
        {d.cases.map((c) => {
          const ok = d.answers[k][c.name] === c.expected;
          return (
            <div className="line" key={c.name}>
              {c.name}
              {c.critical ? " / critical" : ""}
              <span />
              <b className={ok ? "good" : "bad"}>{ok ? "PASS" : "FAIL"}</b>
            </div>
          );
        })}
        <p aria-live="polite">
          {
            [
              "Ana appears twice. The baseline releases even though only one person approved.",
              "The score stays the same. A duplicate is fixed, but a failed check now permits release.",
              "The selected policy counts distinct people and keeps the mandatory check.",
            ][i]
          }
        </p>
        <a className="link" href="#twin">
          Try the Twin Test ↓
        </a>
      </div>
    </section>
  );
}
export function Landing({
  run,
  demo,
  inspect,
}: {
  run: Run;
  demo: Demo;
  inspect: (c: Candidate) => void;
}) {
  return (
    <>
      <Navigation />
      <Hero run={run} inspect={inspect} />
      <Problem demo={demo} />
      <section className="block dark" id="evolution">
        <Engine run={run} inspect={inspect} />
        <details className="stageGuide">
          <summary>Explore the seven stages in orbit</summary>
          <div className="pin"><Orbit hero /></div>
        </details>
      </section>
      <section className="block grid" id="twin">
        <div>
          <small>03 / Seven-case synthetic demo</small>
          <h2><Reveal lines={["The Twin Test"]} /></h2>
          <p>
            Change one fact and compare the decisions. Choose Veto to see what happens when two people approve a release but a check fails.
          </p>
        </div>
        <Twins demo={demo} />
      </section>
      <section className="block" id="laboratory">
        <small>04 / Recorded approvals search · {run.calls} calls</small>
        <div className="grid">
          <h2><Reveal lines={["Agent lineage"]} /></h2>
          <p>
            Each branch adds one rule. Select any version to see what it
            inherited, what it fixed and what it broke.
          </p>
        </div>
        <Lineage run={run} select={inspect} />
      </section>
      <section id="extinction" className="dark block">
        <small>05 / Rejected versions</small>
        <h2>
          <Reveal lines={["Why versions fail"]} />
        </h2>
        <Extinction run={run} inspect={inspect} />
      </section>
      <section id="research" className="block grid">
        <div>
          <small>06 / Research · Qwen2.5 7B</small>
          <h2><Reveal lines={["More correct answers. Two regressions."]} /></h2>
          <div className="comparison">
            <div><small>Baseline</small><strong>36<em>/180</em></strong></div>
            <div><small>V4</small><strong>54<em>/180</em></strong></div>
            <div><small>Decision</small><strong className="bad">Rejected</strong></div>
          </div>
          <p>On a separate internal blind test of Python signatures, V4 fixed 20 errors but lost two correct answers. Both losses involved bound methods. The release rule allowed zero regressions.</p>
          <a className="solid" href={blindReport} target="_blank" rel="noreferrer">
            Read the V4 report ↗
          </a>
          <a className="link modelLink" href="#/lab/models">
            Earlier Qwen study ↗
          </a>
        </div>
        <Protocol />
      </section>
      <footer>
        <div className="foot">
          <div className="footlinks">
            <small>
              Future AGI Hacks
              <br />
              Track 03 / Beat our agent
            </small>
            <a href={repo}>GitHub ↗</a>
            <a href="#/documentation">Documentation</a>
            <a href="#/methodology">Methodology</a>
            <a href="#research">Evaluation protocol</a>
            <a href="#overview">Back to top ↑</a>
          </div>
          <a className="word" href="#overview" aria-label="DARWIN home">
            DARWIN
            <Mark />
          </a>
        </div>
      </footer>
    </>
  );
}
export function Protocol() {
  return (
    <div className="protocol">
      {[
        [
          "Paired evidence",
          "Run each configuration on the same development inputs. A win repairs a baseline error. A loss breaks a previously correct case. One critical loss blocks selection.",
        ],
        [
          "Selection order",
          "Among eligible candidates, prefer more passes, then more complete families, fewer losses, fewer flags and finally earlier evaluation order. A tie can leave the baseline in place.",
        ],
        [
          "Family isolation",
          "Keep entire families together. Freeze the choice before running the baseline and selected policy on reserved families. These examples have already been inspected. They cannot prove generalization.",
        ],
        [
          "Reproduction",
          "Use Exact match for local string comparisons. Future AGI Equals is an optional local scorer. Neither runs the official competition suite.",
        ],
        [
          "Limits",
          "The public experiments change policy flags. Model runs shows a recorded six-strategy Qwen comparison. These are development exercises. No official Track 03 score is available.",
        ],
      ].map(([h, p], i) => (
        <details key={h} open={i === 0}>
          <summary>
            {pad(i + 1)} / {h}
          </summary>
          <p>{p}</p>
        </details>
      ))}
    </div>
  );
}
export function Docs({ method }: { method: boolean }) {
  return (
    <section className="block docs">
      <a href="#overview">← DARWIN</a>
      <h1>{method ? "Methodology" : "Documentation"}</h1>
      {!method && (
        <>
          <p>
            Open the lab to inspect a recorded run. On Render, choose
            Experiments for a fresh public run without a workspace key. For
            local use, run the command below in the project folder with Python
            3.12 or later, then open http://127.0.0.1:8765.
          </p>
          <pre>python3 workbench.py</pre>
          <p>
            Open Experiments, choose a task, call limit and scorer, then run.
            Select a chart point to inspect its mutation. In Champion, download
            the report and matching flags. Run history lasts until reload.
          </p>
          <p>Optional local scorer installation in a virtual environment</p>
          <pre>python3 -m pip install agent-learning-kit==0.3.9</pre>
        </>
      )}
      <Protocol />
      <a className="solid" href="#/lab">
        Launch lab ↗
      </a>
    </section>
  );
}
const beats = [0, 20, 45, 70, 90];
const chapters = ["Duplicate", "Veto", "Compare", "Result"];
export function Tour({ demo: d }: { demo: Demo }) {
  const [time, T] = useState(0),
    [play, P] = useState(
      !matchMedia("(prefers-reduced-motion: reduce)").matches,
    );
  const section = Math.min(3, beats.filter((b) => time >= b).length - 1),
    best = d.results[d.selected],
    base = d.results.baseline;
  const anchor = useRef(0);
  useEffect(() => {
    if (!play) return;
    anchor.current = performance.now() - time * 1000;
    const timer = setInterval(() => {
      const t = Math.min(
        90,
        Math.floor((performance.now() - anchor.current) / 1000),
      );
      T(t);
      if (t === 90) P(false);
    }, 250);
    return () => clearInterval(timer);
  }, [play]);
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "instant" });
  }, [section]);
  function seek(t: number) {
    anchor.current = performance.now() - t * 1000;
    T(t);
  }
  return (
    <section className="tour">
      <header className="row">
        <a className="brand" href="#overview" aria-label="Exit demo">
          <Mark /> DARWIN
        </a>
        <small>
          Synthetic replay{" "}
          <time>
            {Math.floor(time / 60)}:{pad(time % 60)} / 1:30
          </time>
        </small>
        <button
          onClick={() => {
            if (time === 90) seek(0);
            P(!play);
          }}
        >
          {play ? "Pause" : time === 90 ? "Replay" : "Play"}
        </button>
        <button disabled={!section} onClick={() => seek(beats[section - 1])}>
          Back
        </button>
        {section < 3 ? (
          <button onClick={() => seek(beats[section + 1])}>Next →</button>
        ) : (
          <a className="solid" href="#/lab">
            Lab ↗
          </a>
        )}
      </header>
      <nav className="chapters" aria-label="Replay chapters">
        {chapters.map((label, i) => (
          <button
            key={label}
            aria-current={section === i ? "step" : undefined}
            onClick={() => seek(beats[i])}
          >
            <span>{pad(i + 1)}</span>{" "}
            {label}
            <i
              style={{
                transform:
                  "scaleX(" +
                  Math.max(
                    0,
                    Math.min(1, (time - beats[i]) / (beats[i + 1] - beats[i])),
                  ) +
                  ")",
              }}
            />
          </button>
        ))}
      </nav>
      <div className="grid" key={section}>
        <div>
          <small className="eyebrow">
            {
              [
                "Baseline error",
                "Critical regression",
                "Policy comparison",
                "Selected policy",
              ][section]
            }
          </small>
          <h1 key={section} className="chapterTitle">
            {
              [
                "Two votes. One person.",
                "The repair drops a veto.",
                "Equal scores. Different risks.",
                "Keep both rules.",
              ][section]
            }
          </h1>
          <p>
            {
              [
                "Ana approves twice. The baseline counts two votes and releases. The rule requires two different people.",
                "Counting unique names fixes the duplicate. But the new policy ignores a failed check and releases anyway.",
                "Baseline and Drops Veto both pass six cases. Only Drops Veto breaks a critical check the baseline handled correctly. DARWIN rejects it.",
                "Distinct and Green passes " +
                  best.passed +
                  " of " +
                  best.total +
                  " cases, up from " +
                  base.passed +
                  ". These are synthetic cases from two known families. Performance on unseen tasks remains untested.",
              ][section]
            }
          </p>
        </div>
        {section < 2 ? (
          <div onChangeCapture={() => P(false)}>
            <Twins demo={d} initial={section ? "veto" : "duplicate"} />
          </div>
        ) : section === 2 ? (
          <div className="policyList">
            {Object.entries(d.results).map(([k, v]) => (
              <div
                className={"line" + (k === d.selected ? " chosen" : "")}
                key={k}
              >
                {title(k)}
                <b>
                  {v.passed}/{v.total}
                </b>
                <span className={v.eligible ? "good" : "bad"}>
                  {v.critical_losses.length
                    ? "Critical veto"
                    : k === d.selected
                      ? "Selected"
                      : v.eligible
                        ? "Eligible"
                        : "Declined"}
                </span>
              </div>
            ))}
          </div>
        ) : (
          <div className="outcome dark">
            <small>Cases passed / synthetic replay</small>
            <div className="resultScore">
              {base.passed}
              <span> → </span>
              {best.passed}
              <em> / {best.total}</em>
            </div>
            <h2>{title(d.selected)}</h2>
            <p>
              {best.full_families.length} complete families ·{" "}
              {best.critical_losses.length} critical losses
            </p>

            <button
              className="solid"
              onClick={() => download(d, "seven-cases")}
            >
              Download evidence ↓
            </button>
          </div>
        )}
      </div>
    </section>
  );
}
