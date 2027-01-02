import {
  useEffect,
  useRef,
  useState,
  type ReactNode,
  type CSSProperties,
} from "react";
import {
  type Demo,
  type Run,
  title,
  download,
  pad,
  lineage,
  id,
} from "./model.ts";
import { Mark, Orbit } from "./Orbit";
import { Twins } from "./Experiments";
import data from "./study.json";
import { Features, Flow, Art } from "./Plates";
import { Explorer } from "./Explorer";
import "./landing.css";

export const repo = "https://github.com/debjit02-rgb/DARWIN";
const links = [
  ["Engine", "#engine"],
  ["Architecture", "#architecture"],
  ["Experiments", "#laboratory"],
  ["Evidence", "#research"],
  ["FAQ", "#faq"],
  ["GitHub", repo],
];
const destination = [
  ...links,
  ["Home", "#overview"],
  ["Judge Mode", "#/judge"],
  ["Optimization efficiency", "#/lab/efficiency"],
  ["Future AGI evidence", "#/lab/evidence"],
  ["Open laboratory", "#/lab"],
  ["Run experiments", "#/lab/experiments"],
  ["Recorded Qwen", "#/lab/models"],
  ["Documentation", "#/documentation"],
  ["Replay evolution", "#/demo"],
];
const clamp = (x: number) => Math.max(0, Math.min(x));
function Roll({ children }: { children: string }) {
  return (
    <span className="roll">
      {[...children].map((c, i) => (
        <span key={i} style={{ transitionDelay: i * 11 + "ms" }} data-alt={c}>
          {c}
        </span>
      ))}
    </span>
  );
}
function Ticket({ href, children }: { href: string; children: string }) {
  return (
    <a className="stub" href={href} aria-label={children}>
      {children.split(" ").map((c) => (
        <span key={c}>
          <Roll>{c}</Roll>
        </span>
      ))}
    </a>
  );
}
function Heading({ children }: { children: ReactNode }) {
  return <h2 className="unmask">{children}</h2>;
}
function Navigation() {
  const [menu, setMenu] = useState(false),
    [query, setQuery] = useState("");
  const modal = useRef<HTMLDialogElement>(null),
    dock = useRef<HTMLElement>(null);
  const open = () => {
    setMenu(false);
    setQuery("");
    modal.current?.showModal();
    modal.current?.querySelector("input")?.focus();
  };
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (e.key === "Escape") setMenu(false);
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        open();
      }
    }
    function outside(e: Event) {
      if (!dock.current?.contains(e.target as Node)) setMenu(false);
    }
    document.addEventListener("keydown", key);
    document.addEventListener("pointerdown", outside);
    return () => {
      document.removeEventListener("keydown", key);
      document.removeEventListener("pointerdown", outside);
    };
  }, []);
  const matches = destination.filter(([s]) =>
    s.toLowerCase().includes(query.toLowerCase()),
  );
  return (
    <>
      <nav className="dock" aria-label="DARWIN sections" ref={dock}>
        <div>
          <a
            href="#overview"
            aria-label="DARWIN home"
            onClick={() => setMenu(false)}
          >
            <Mark />
          </a>
          <button
            className="toggleMenu"
            aria-expanded={menu}
            onClick={() => setMenu(!menu)}
          >
            Menu <span>{menu ? "−" : "+"}</span>
          </button>
          <div className="jumpLinks" data-open={menu}>
            {links.map(([label, href]) => (
              <a
                key={href}
                aria-label={label}
                href={href}
                onClick={() => setMenu(false)}
              >
                <Roll>{label}</Roll>
              </a>
            ))}
          </div>
        </div>
      </nav>
      <button
        className="pageMap"
        aria-label="Search pages"
        aria-keyshortcuts="Meta+k Control+k"
        onClick={open}
      >
        {Array.from({ length: 18 }, (_, i) => (
          <i key={i} style={{ width: 12 + ((i * 17) % 30) + "%" }} />
        ))}
        <span>⌘ K</span>
      </button>
      <dialog className="jumpBox" ref={modal} aria-label="Search DARWIN">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (matches.length) {
              modal.current?.close();
              location.href = matches[0][1];
            }
          }}
        >
          <input
            placeholder="Find a page"
            aria-label="Find a page"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <button type="button" onClick={() => modal.current?.close()}>
            Close
          </button>
        </form>
        {matches.map(([s, url]) => (
          <a key={s} href={url} onClick={() => modal.current?.close()}>
            {s} ↗
          </a>
        ))}
        {!matches.length && "No matches"}
      </dialog>
    </>
  );
}
function Hero() {
  return (
    <div className="intro" id="overview">
      <div className="pin">
        <div className="paper">
          <div className="heroText">
            <small>DARWIN / Agent evolution laboratory</small>
            <h1 aria-label="Intelligence. Under natural selection.">
              {["Intelligence.", "Under natural selection."].map((s, j) => (
                <span key={j}>
                  {s.split(" ").map((word, k) => (
                    <span key={word}>
                      {[...word].map((c, i) => (
                        <i
                          key={i}
                          style={{
                            animationDelay:
                              100 + j * 115 + k * 60 + i * 14 + "ms",
                          }}
                        >
                          {c}
                        </i>
                      ))}
                    </span>
                  ))}
                </span>
              ))}
            </h1>
            <p>
              DARWIN evolves AI agents, tests competing strategies and rejects
              improvements that break previously working behaviour.
            </p>
            <div className="choices">
              <Ticket href="#/judge">Start Judge Mode</Ticket>
              <a
                className="replayLink"
                href="#/demo"
                aria-label="Replay evolution"
              >
                <Roll>Replay evolution</Roll>
                <span>▶ 90s / Synthetic replay</span>
              </a>
            </div>
          </div>
          <a className="scrollLink" href="#problem">
            <Mark />
            Scroll to investigate
          </a>
        </div>
        <Orbit hero />
        <div className="revealScore" aria-hidden="true">
          <small>Recorded Qwen2.5 7B / Development</small>
          <div>6 → 15</div>
          <small>One regression blocked release</small>
        </div>
      </div>
    </div>
  );
}
const cases = data.dev.map((r) => ({ ...r, old: r.before === r.expected }));
const corrections = cases.filter((c) => !c.old && c.passed).length,
  losses = cases.filter((c) => c.old && !c.passed).length;
const original = cases.filter((c) => c.old).length,
  candidate = original + corrections - losses;
function Problem() {
  return (
    <section id="problem">
      <div className="receiptStage">
        <div>
          <Heading>A better score can hide a worse agent.</Heading>
          <p>
            Qwen2.5 7B fixed ten Python signatures but broke one it had solved
            before. Follow the same 18 cases through both policies.
          </p>
          <div className="odometer" aria-label="6 to 15 correct">
            {[0, 1].map((i) => (
              <span key={i}>
                <b>
                  {Array.from({ length: i ? 11 : 2 }, (_, j) => (
                    <i key={j}>{!i && !j ? "" : j % 10}</i>
                  ))}
                </b>
              </span>
            ))}
          </div>
          <small>
            Correct / 18 <em>Recorded · Seed {data.seed}</em>
          </small>
        </div>
        <div className="caseTape">
          <div>
            <header>
              Development <span>Before / After</span>
            </header>
            {cases.map((c, i) => (
              <div key={c.key} data-loss={c.old && !c.passed}>
                <span>
                  {pad(i + 1)} {c.key.split("/")[1]}
                </span>
                <i />
                {c.old ? "✓" : "×"} → {c.passed ? "✓" : "×"}
              </div>
            ))}
            <footer>
              +{corrections} fixes · −{losses} loss <br />
              Reserved 3/7 · Release blocked
            </footer>
          </div>
        </div>
      </div>
    </section>
  );
}
const previews = import.meta.glob<string>("./previews/*.jpg", {
  eager: true,
  query: "?url",
  import: "default",
});
const gallery = [
  [
    "Synthetic approvals",
    "experiments",
    "Deterministic",
    "12/12 dev · 8/8 reserved",
  ],
  [
    "Python signatures",
    "experiments",
    "Deterministic",
    "18/18 dev · 7/7 reserved",
  ],
  ["Qwen2.5 7B", "models", "Recorded model", "15/18 dev · 3/7 reserved"],
  ["Twin Test", "twin-test", "Synthetic", "Compare paired inputs"],
  [
    "Regression ledger",
    "regressions",
    "Run inspection",
    "Inspect new failures",
  ],
  ["Evolution lineage", "lineage", "Run inspection", "Trace inherited flags"],
];
function Gallery({ runs, onRun }: { runs: Run[]; onRun: (i: number) => void }) {
  return (
    <section className="coal gallery" id="laboratory">
      <Heading>Six ways to inspect a change.</Heading>
      <p>
        Run either deterministic task with a 256-prediction limit to reproduce
        the first two previews. The Qwen study is a recording. The inspection
        tools follow the selected laboratory run.
      </p>
      <div>
        {gallery.map(([name, page, kind, note], i) => {
          const run = runs[i === 1 ? 3 : 0];
          const values = [
            run.candidates[0].passed,
            run.candidates[run.selected].passed,
          ];
          return (
            <a
              key={name}
              id={
                [
                  "approvals",
                  "python",
                  "model",
                  "twin",
                  "extinction",
                  "ancestry",
                ][i]
              }
              href={"#/lab/" + page}
              onClick={() => {
                if (i < 2) onRun(i === 1 ? 3 : 0);
              }}
              onPointerMove={(e) => {
                const el = e.currentTarget,
                  b = el.getBoundingClientRect();
                el.style.setProperty(
                  "--mx",
                  clamp((e.clientX - b.left) / b.width) * 100 + "%",
                );
                el.style.setProperty(
                  "--my",
                  clamp((e.clientY - b.top) / b.height) * 100 + "%",
                );
              }}
            >
              <div>
                <Art index={[0, 4, 8, 5, 6, 7][i]} compact />
                <img
                  loading="lazy"
                  decoding="async"
                  alt=""
                  src={previews["./previews/" + i + ".jpg"]}
                />
                <strong>
                  {
                    [
                      values.join(" → "),
                      values.join(" → "),
                      "3 / 7",
                      "A ⇄ B",
                      "＋ / −",
                      lineage(run, run.candidates[run.selected])
                        .map((c) => id(c.id))
                        .join(" → "),
                    ][i]
                  }
                </strong>
                <small>
                  {kind}
                  <br />
                  {note}
                </small>
              </div>
              <span>{name} ↗</span>
              <span>{kind}</span>
            </a>
          );
        })}
      </div>
    </section>
  );
}
function Comparison() {
  const [after, setAfter] = useState(true);
  return (
    <section id="research">
      <Heading>
        Two policies.
        <br />
        One release decision.
      </Heading>
      <div className="comparison">
        <div>
          <small>Recorded Qwen2.5 7B / Development</small>
          <strong key={String(after)}>
            {after ? candidate : original}
            <span>/18</span>
          </strong>
        </div>
        <div>
          <small>
            {after
              ? "Candidate / schema + defaults"
              : "Original / unchanged prompt"}
          </small>
          {[
            ["Corrections", after ? corrections : 0],
            ["Regressions", after ? losses : 0],
            ["Reserved", after ? "3/7" : "0/7"],
            ["Release", after ? "Blocked" : "Reference"],
          ].map(([s, n], i) => (
            <div
              className="statRow"
              key={s}
              style={{ "--i": i } as CSSProperties}
            >
              <span>
                {pad(i + 1)} / {s}
              </span>
              <b key={String(n)}>{n}</b>
            </div>
          ))}
          <div className="choices">
            <div>
              {["Original", "Candidate"].map((s, i) => (
                <button
                  aria-pressed={after === !!i}
                  key={s}
                  onClick={() => setAfter(!!i)}
                >
                  {s}
                </button>
              ))}
            </div>
            <a href="#/lab/models">Study ↗</a>
          </div>
        </div>
      </div>
      <small>Internal study · Three seeds · No official benchmark score</small>
    </section>
  );
}
const faq = [
  [
    "What does DARWIN change?",
    "The deterministic engine adds one rule at a time to an eligible parent. The recorded Qwen study changes instructions and output structure. Model weights stay fixed.",
  ],
  [
    "What counts as a regression?",
    "A case passes under the original policy and fails under the candidate. A higher total can hide that loss.",
  ],
  [
    "Why was Qwen blocked?",
    "The candidate returned (none) for statistics.quantiles instead of data. It also missed a required revision keyword in a twin test.",
  ],
  [
    "Are the public experiments model calls?",
    "No. Approvals and Python signatures use deterministic functions. Exact match compares their strings with known answers.",
  ],
  [
    "How does selection work?",
    "The engine ranks eligible candidates by passes, complete families, fewer losses, fewer flags and earlier evaluation order. A critical loss disqualifies a candidate.",
  ],
  [
    "What does a twin test change?",
    "One detail. An optional keyword should leave a required argument list unchanged. A mandatory one should add a name.",
  ],
  [
    "Do reserved cases prove generalization?",
    "No. Related families stay together and selection freezes before reserved scoring. These small internal sets have already been inspected.",
  ],
  [
    "How can I reproduce the results?",
    "Open Experiments, choose a task, select 256 predictions and Exact match. Compare with the corresponding packaged recording. The Qwen tab replays a separate study.",
  ],
  [
    "What happens if the API is offline?",
    "After the page loads, six packaged runs and the Qwen evidence remain available. Choose Replay in run history.",
  ],
  [
    "Is this the Track 03 benchmark?",
    "No. These examples measure specific failure modes on internal tasks. They do not establish a competition score.",
  ],
];
function Questions() {
  const [active, set] = useState(0);
  return (
    <section className="coal questions" id="faq">
      <div>
        <Heading>Before you run</Heading>
        <Ticket href="#/documentation">Read documentation</Ticket>
      </div>
      <div>
        {faq.map(([q, a], i) => (
          <article key={q}>
            <h3>
              <button
                aria-expanded={active === i}
                aria-controls={"answer" + i}
                onClick={() => set(i === active ? -1 : i)}
              >
                <span>Q.0{pad(i + 1)} /</span>
                {q}
                <b>+</b>
              </button>
            </h3>
            <div id={"answer" + i} aria-hidden={active !== i}>
              <p>{a}</p>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
function Close() {
  return (
    <footer>
      <div className="exitTrack">
        <div>
          <Orbit />
          <div className="island">
            <Heading>
              See what
              <br />
              survives.
            </Heading>
            <Ticket href="#/lab">Open laboratory</Ticket>
          </div>
        </div>
      </div>
      <div className="endPaper">
        <div className="edge" aria-hidden="true">
          {Array.from({ length: 160 }, (_, i) => (
            <span
              key={i}
              style={{
                height: 8 + ((i * 71) % 43) + 18 * Math.sin(i * 0.5) + "px",
              }}
            >
              {"DARWIN"[i % 6]}
            </span>
          ))}
        </div>
        <div>
          <a href="#overview">
            <Mark />
            DARWIN
            <br />
            Agent evolution laboratory
          </a>
          <p>
            Compare policies, inspect losses and trace the decision back to a
            single case.
          </p>
        </div>
        <div>
          <small>Laboratory</small>
          <a href="#/lab">Open laboratory</a>
          <a href="#/lab/experiments">Run experiments</a>
          <a href="#/lab/models">Recorded evidence</a>
        </div>
        <div>
          <small>Resources</small>
          <a href="#/documentation">Documentation</a>
          <a href="#/methodology">Methodology</a>
          <a href={repo}>GitHub ↗</a>
        </div>
        <small>
          Future AGI Hacks / Track 03 <a href="#overview">Back to top ↑</a>
        </small>
      </div>
    </footer>
  );
}
function Boundary() {
  return (
    <div className="boundary" aria-hidden="true">
      {Array.from({ length: 124 }, (_, i) => (
        <i
          key={i}
          style={{ height: 14 + ((i * 79) % 51) + 12 * Math.cos(i) + "%" }}
        >
          {"DARWIN+/0"[i % 9]}
        </i>
      ))}
    </div>
  );
}
function useStory() {
  useEffect(() => {
    const root = document.querySelector<HTMLElement>(".story")!,
      find = (s: string) => root.querySelector<HTMLElement>(s)!;
    const jumpLinks = links.slice(0, -1).map(([, s]) => find(s)),
      anchors = root.querySelectorAll(".jumpLinks a");
    const map = find(".pageMap");
    const paper = find("#problem"),
      receipt = find(".caseTape>div"),
      rows = receipt.querySelectorAll(":scope>div"),
      digits = find(".odometer").querySelectorAll("b");
    const exit = find(".exitTrack"),
      island = find(".island");
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    const reveal = new IntersectionObserver(
      (entries) =>
        entries.forEach((e) => {
          e.target.classList.toggle(
            "arrived",
            e.isIntersecting || e.boundingClientRect.top < 0,
          );
        }),
      { rootMargin: "0px 0px -6% 0px" },
    );
    root
      .querySelectorAll(".unmask,.gallery a,.comparison,.machine")
      .forEach((el) => reveal.observe(el));
    let frame = 0,
      last = -1,
      active = -1;
    function draw() {
      frame = 0;
      const h = innerHeight;
      const index = jumpLinks.reduce(
        (n, el, i) => (el.getBoundingClientRect().top < h * 0.45 ? i : n),
        -1,
      );
      if (active !== index) {
        anchors[active]?.removeAttribute("aria-current");
        anchors[index]?.setAttribute("aria-current", "location");
        active = index;
      }
      map.style.setProperty(
        "--progress",
        String(
          clamp(
            scrollY / Math.max(1, document.documentElement.scrollHeight - h),
          ),
        ),
      );
      const rect = paper.getBoundingClientRect(),
        end = exit.getBoundingClientRect();
      if (rect.top < h && rect.bottom > 0) {
        const t = motion.matches
          ? 1
          : clamp(
              (-rect.top /
                Math.max(
                  1,
                  rect.height - paper.firstElementChild!.clientHeight,
                )) *
                1.15,
            );
        const n = Math.floor(t * cases.length);
        if (last !== n) {
          rows[last]?.removeAttribute("data-current");
          rows[n]?.setAttribute("data-current", "");
          last = n;
          const value =
            original +
            cases
              .slice(0, n)
              .reduce((v, c) => v + Number(c.passed) - Number(c.old), 0);
          digits[0].style.transform =
            "translateY(" + -100 * Math.floor(value / 10) + "%)";
          digits[1].style.transform =
            "translateY(" + -100 * (value % 10) + "%)";
        }
        // The active line stays inside the paper window, even on short displays.
        const windowHeight = receipt.parentElement!.clientHeight;
        const line = rows[n] as HTMLElement | undefined;
        const offset = line
          ? Math.min(
              receipt.offsetHeight - windowHeight,
              receipt.offsetHeight - line.offsetTop - line.offsetHeight,
            )
          : 0;
        receipt.style.transform = "translateY(" + Math.max(0, offset) + "px)";
      }
      if (end.top < h && end.bottom > 0)
        island.style.setProperty(
          "--open",
          String(motion.matches ? 1 : clamp((h * 0.6 - end.top) / h)),
        );
    }
    function queue() {
      if (!frame) frame = requestAnimationFrame(draw);
    }
    const observer = new ResizeObserver(queue);
    observer.observe(root);
    observer.observe(receipt);
    window.addEventListener("scroll", queue, { passive: true });
    window.addEventListener("resize", queue);
    motion.addEventListener("change", queue);
    draw();
    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      reveal.disconnect();
      window.removeEventListener("scroll", queue);
      window.removeEventListener("resize", queue);
      motion.removeEventListener("change", queue);
    };
  }, []);
}
export function Landing({
  runs,
  onRun,
}: {
  runs: Run[];
  onRun: (i: number) => void;
}) {
  useStory();
  return (
    <div className="story">
      <Navigation />
      <Hero />
      <Problem />
      <Boundary />
      <Features run={runs[0]} />
      <Explorer runs={runs} />
      <Flow />
      <Boundary />
      <Gallery runs={runs} onRun={onRun} />
      <Comparison />
      <Boundary />
      <Questions />
      <Close />
    </div>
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
            Open the lab to inspect a recorded run. On the hosted site, choose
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
            <span>{pad(i + 1)}</span> {label}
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
