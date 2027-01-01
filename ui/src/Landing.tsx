import { useEffect, useRef, useState } from "react";
import {
  type Demo,
  type Run,
  type Candidate,
  title,
  download,
  pad,
} from "./model.ts";
import { Mark, Orbit } from "./Orbit";
import { Engine, Twins } from "./Experiments";
import { Lineage, Extinction } from "./Lineage";
export const repo = "https://github.com/debjit02-rgb/DARWIN";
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
              {s === "twin" ? "Twin Test" : s}
            </a>
          ),
        )}
        <a href={repo} target="_blank" rel="noreferrer">
          GitHub
        </a>
        <a className="spot" href="#/lab">
          Launch lab <LaunchIcon />
        </a>
      </div>
    </nav>
  );
}
function Reveal({ lines, hero = false }: { lines: string[]; hero?: boolean }) {
  const el = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    const node = el.current;
    if (!node || hero || !("IntersectionObserver" in window) ||
        matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return;
      node.classList.add("inView");
      observer.disconnect();
    }, { rootMargin: "0px 0px -4% 0px" });
    observer.observe(node);
    return () => observer.disconnect();
  }, [hero]);
  let index = 0;
  return <span ref={el} className={hero ? "typeReveal inView" : "typeReveal"}>
    <span className="spokenTitle">{lines.join(" ")}</span>
    <span aria-hidden="true">
      {lines.map((line, i) => <span key={line}>
        {i > 0 && <br />}
        {line.split(" ").map((word, j) =>
          <span key={j}>{j > 0 && " "}<span className="typeWord"
            style={{animationDelay: (index++ * (hero ? 78 : 39)) + "ms"}}>
            {word}
          </span></span>)}
      </span>)}
    </span>
  </span>;
}
function Hero({ demo }: { demo: Demo }) {
  return (
    <div className="intro" id="overview">
      <div className="pin">
        <div className="paper">
          <div className="heroText">
            <small className="eyebrow">AI agent evolution lab</small>
            <h1><Reveal hero lines={["Better agents.", "Fewer regressions."]} /></h1>
            <p>
              DARWIN tests each change against your original agent and rejects any version that breaks a critical case.
            </p>
            <div className="cta">
              <a className="watch" href="#/demo">
                <svg
                  viewBox="0 0 16 16"
                  width="14"
                  height="14"
                  aria-hidden="true"
                >
                  <path fill="currentColor" d="M3 1 15 8 3 15Z" />
                </svg>
                Run demo <time dateTime="PT90S">90s</time>
              </a>
              <a href="#/lab">Launch lab <LaunchIcon /></a>
            </div>
          </div>
          <a className="scrollLink" href="#problem">
            <span aria-hidden="true">↓</span> Explore the evidence
          </a>
        </div>
        <Orbit hero />
        <div className="revealScore" aria-hidden="true">
          <small>Same score. Different risk.</small>
          <div>
            {demo.results.baseline.passed}/{demo.cases.length} <span>vs</span>{" "}
            {demo.results.drops_veto.passed}/{demo.cases.length}
          </div>
          <small>Baseline &nbsp; / &nbsp; Drops Veto</small>
        </div>
      </div>
    </div>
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
        <h2><Reveal lines={["A passing score can hide a dangerous change."]} /></h2>
        <p>
          Counting votes lets Ana approve a release twice. Counting people fixes
          that. But what happens if the repair also skips a failed check?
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
              {title(p)}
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
          Change the evidence ↓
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
      <Hero demo={demo} />
      <Problem demo={demo} />
      <section className="block dark" id="evolution">
        <Engine run={run} inspect={inspect} />
      </section>
      <section className="block grid" id="twin">
        <div>
          <small>03 / Seven-case synthetic demo</small>
          <h2><Reveal lines={["The Twin Test"]} /></h2>
          <p>
            One fact can change the right answer. Keep the original fixed and
            choose a twin. Try a veto after removing the duplicate.
          </p>
        </div>
        <Twins demo={demo} />
      </section>
      <section className="block" id="laboratory">
        <small>04 / Recorded approvals search · {run.calls} calls</small>
        <div className="grid">
          <h2><Reveal lines={["Genetic inheritance"]} /></h2>
          <p>
            Each branch adds one rule. Select any version to see what it
            inherited, what it fixed and what it broke.
          </p>
        </div>
        <Lineage run={run} select={inspect} />
      </section>
      <section id="extinction" className="dark block">
        <small>05 / Extinction chamber</small>
        <h2>
          <Reveal lines={["Not every improvement", "deserves to survive."]} />
        </h2>
        <Extinction run={run} inspect={inspect} />
      </section>
      <section id="research" className="block grid">
        <div>
          <small>06 / Research</small>
          <h2><Reveal lines={["What counts as proof?"]} /></h2>
          <a className="solid" href="#/lab">
            Launch lab ↗
          </a>
          <a className="link modelLink" href="#/lab/models">
            Explore the Qwen study ↗
          </a>
        </div>
        <Protocol />
      </section>
      <footer>
        <div className="horizon">
          <Orbit />
          <div className="fringe" aria-hidden="true">
            {Array.from({ length: 126 }, (_, i) => (
              <span
                key={i}
                style={{
                  height: 12 + Math.sin(i * 0.5) * 12 + ((i * 13) % 23) + "px",
                }}
              >
                {"DARWIN"[i % 6]}
              </span>
            ))}
          </div>
        </div>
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
          <a className="word" href="#overview">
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
          "The public experiments change policy flags. Model runs shows a recorded six-strategy Qwen comparison. These are development exercises. Official Track 03 scores and hosted traces are unavailable.",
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
