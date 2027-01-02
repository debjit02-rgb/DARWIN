import { useEffect, useState, useRef } from "react";
import { type Run, pad, id, lineage } from "./model";
import data from "./study.json";

const steps = [
  [
    "Baseline analysis",
    "Start with the unchanged prompt. Six of 18 Python signatures pass. Keep the answer to each case so that every later change has a reference.",
  ],
  [
    "Failure detection",
    "Locate the missing name. In the required twin of run(policy), the model still returns policy alone. Adding revision changes the right answer.",
  ],
  [
    "Prompt mutation",
    "Change the instructions and test the result. The recorded study combined structured names with an explicit rule for arguments that have defaults.",
  ],
  [
    "Structured configuration",
    "In the deterministic approvals task, flags specify which rules the agent applies. Each child inherits its parent’s flags and adds one.",
  ],
  [
    "Fitness evaluation",
    "Measure more than the total. Count complete families, compare losses and prefer the smaller policy when performance ties.",
  ],
  [
    "Twin testing",
    "Add the same keyword twice. Giving it a default keeps the expected list short. Making it mandatory must change the answer.",
  ],
  [
    "Regression detection",
    "The original prompt correctly extracted data from quantiles. The candidate returned an empty result. That previously working case now fails.",
  ],
  [
    "Genetic inheritance",
    "Follow the selected approval policy from its parent back to the root. Each branch records one decision and its measured effect.",
  ],
  [
    "Failure memory",
    "Keep case names with the change that broke them. Removing the defaults rule recovered quantiles but cost five other correct answers in the recorded study.",
  ],
  [
    "Release selection",
    "Freeze the candidate before checking reserved examples. The Qwen study improved from zero to three of seven, but a regression and incomplete twins blocked release.",
  ],
];
// A rotating point cloud projected onto a monospace grid. Each surface has
// its own geometry, while all ten use the same depth and luminance mapping.
const { sin, cos, PI } = Math;
function surface(k: number, u: number, v: number, t: number) {
  const a = u * 2 * PI,
    b = v * 2 * PI,
    y = v * 2 - 1,
    r = 0.68 + 0.22 * cos(b);
  switch (k) {
    case 0:
      return [
        Math.round((u - 0.5) * 10) / 5,
        Math.round(y * 4) / 4,
        0.23 * sin(8 * a + t) * cos(b),
      ];
    case 1:
      return [r * cos(a), r * sin(a), 0.3 * sin(b) + 0.32 * cos(t * 2)];
    case 2:
      return [
        sin(b * 2 + t) * 0.36 + u - 0.5,
        y,
        0.45 * cos(b * 2 + t) + 0.05 * sin(a),
      ];
    case 3:
      return [
        (u - 0.5) * 1.6,
        0.8 * y,
        0.4 * Math.sign(sin(a * 3)) + 0.13 * sin(t + b * 2),
      ];
    case 4:
      return [u * 2 - 1, y, 0.6 * cos(a - 2 * t) * sin(b + t)];
    case 5:
      return [
        Math.sign(y) * 0.52 + 0.32 * cos(a),
        Math.abs(y) * 1.9 - 0.95,
        0.32 * sin(a),
      ];
    case 6:
      return [
        cos(a) * sin(b) * 0.8 + 0.18 * Math.sign(sin(a)),
        cos(b) * 0.86,
        sin(a) * sin(b),
      ];
    case 7:
      return [
        y * Math.sign(sin(a * 3)) * 0.65 + 0.08 * cos(a),
        y,
        0.3 * sin(a) + 0.3 * Math.sign(cos(a)) * y,
      ];
    case 8:
      return [u * cos(b * 3 + a + t), u * sin(b * 3 + a + t), 0.7 * y];
    default:
      return [r * cos(a), r * sin(a), 0.36 * sin(b) + 0.18 * sin(3 * a + t)];
  }
}
export function Art({
  index,
  compact = false,
}: {
  index: number;
  compact?: boolean;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const el = ref.current!,
      ctx = el.getContext("2d")!;
    const mq = matchMedia("(prefers-reduced-motion: reduce)");
    let active = false,
      frame = 0,
      last = -100,
      angle = 0,
      aim = 0;
    const cols = compact ? 86 : 90,
      rows = compact ? 28 : 54,
      depth = new Float32Array(cols * rows);
    const chars = ".·:i1+%#@DARWIN";
    // Rasterize each brightness level once instead of shaping thousands of letters per frame.
    const glyphs = document.createElement("canvas");
    glyphs.width = chars.length * 10;
    glyphs.height = 16;
    const ink = glyphs.getContext("2d")!;
    ink.font = "16px Mono,monospace";
    ink.fillStyle = "white";
    for (let i = 0; i < chars.length; i++) {
      ink.globalAlpha = 0.16 + (0.84 * i) / (chars.length - 1);
      ink.fillText(chars[i], i * 10, 14);
    }
    function paint(now: number) {
      frame = 0;
      if (!active || document.hidden) return;
      if (!mq.matches) frame = requestAnimationFrame(paint);
      if (now - last < 1000 / (compact ? 16 : 30) && !mq.matches) return;
      last = now;
      angle += (aim - angle) * 0.14;
      const t = mq.matches ? 0 : now * 0.00055,
        rot = 0.48 * sin(t) + angle;
      depth.fill(-3);
      for (let i = 0; i < 6500; i++) {
        const [x, y, z] = surface(
          index,
          (i % 100) / 100,
          Math.floor(i / 100) / 64,
          t,
        );
        const X = Math.round(
            (0.5 + 0.38 * (x * cos(rot) - z * sin(rot))) * cols,
          ),
          Y = Math.round(rows * (0.5 + 0.39 * y + 0.065 * z));
        if (X >= 0 && X < cols && Y >= 0 && Y < rows)
          depth[X + Y * cols] = Math.max(
            depth[X + Y * cols],
            z * cos(rot) + x * sin(rot),
          );
      }
      ctx.clearRect(0, 0, el.width, el.height);

      for (let i = 0; i < depth.length; i++) {
        const z = depth[i];
        if (z === -3) continue;
        const light = Math.max(
          0,
          Math.min(1, (z + 1) * 0.45 + 0.16 * cos(i * 0.15 + t * 4)),
        );
        ctx.drawImage(
          glyphs,
          Math.floor(light * (chars.length - 1)) * 10,
          0,
          10,
          16,
          (i % cols) * 10,
          Math.floor(i / cols) * 16,
          10,
          16,
        );
      }
    }
    function start() {
      cancelAnimationFrame(frame);
      last = -100;
      frame = requestAnimationFrame(paint);
    }
    function move(e: PointerEvent) {
      aim = e.offsetX / el.clientWidth - 0.5;
    }
    const io = new IntersectionObserver(([entry]) => {
      active = entry.isIntersecting;
      start();
    });
    io.observe(el);
    document.addEventListener("visibilitychange", start);
    mq.addEventListener("change", start);
    el.addEventListener("pointermove", move);
    return () => {
      io.disconnect();
      cancelAnimationFrame(frame);
      document.removeEventListener("visibilitychange", start);
      mq.removeEventListener("change", start);
      el.removeEventListener("pointermove", move);
    };
  }, [index, compact]);
  return (
    <canvas
      ref={ref}
      width={compact ? 860 : 900}
      height={compact ? 448 : 864}
      aria-hidden="true"
    />
  );
}
function Diagram({ n, run }: { n: number; run: Run }) {
  const path = lineage(run, run.candidates[run.selected]);
  const lost = data.dev.find((x) => !x.passed && x.expected === x.before)!;
  switch (n) {
    case 0:
      return (
        <div className="matrix">
          {data.dev.map((x, i) => (
            <span
              key={i}
              data-on={x.before === x.expected}
              style={{ animationDelay: i * 60 + "ms" }}
            >
              {pad(i + 1)} {x.before === x.expected ? "✓" : "×"}
            </span>
          ))}
        </div>
      );
    case 1:
      return (
        <div className="scan">
          run(policy, *, <mark>revision</mark>)<hr />
          Returned　policy
          <br />
          Missing　 revision
        </div>
      );
    case 2:
      return (
        <div className="diff">
          <del>− Original instructions</del>
          <ins>+ Structured names</ins>
          <ins>+ Exclude defaults</ins>
        </div>
      );
    case 3:
      return (
        <div className="flags">
          {run.genes.map((g, i) => (
            <div key={g}>
              {g}
              <b style={{ animationDelay: i * 0.24 + "s" }}>
                {run.policy.flags.includes(g) ? "01" : "00"}
              </b>
            </div>
          ))}
        </div>
      );
    case 4:
      return (
        <div className="bars">
          {run.candidates.map((c) => (
            <b
              key={c.id}
              data-win={c.id === run.selected}
              style={{
                height: (100 * c.passed) / run.size + "%",
                animationDelay: c.id * 0.05 + "s",
              }}
              title={id(c.id) + " · " + c.passed}
            />
          ))}
        </div>
      );
    case 5:
      return (
        <div className="twinned">
          {data.twins.slice(0, 2).map((x) => (
            <div key={x.key}>
              {x.key.split("/").pop()}
              <hr />
              {x.expected}
              <br />
              <b>{x.passed ? "✓ PASS" : "× MISS"}</b>
            </div>
          ))}
        </div>
      );
    case 6:
      return (
        <div className="loss">
          {lost.key}
          <hr />
          {lost.before} → <mark>{lost.after}</mark>
        </div>
      );
    case 7:
      return (
        <svg viewBox="0 0 320 164" className="familyChart">
          {path.map((c, i) => (
            <g
              key={c.id}
              transform={
                "translate(" + (28 + i * 85) + " " + (130 - i * 33) + ")"
              }
            >
              {i < path.length - 1 && (
                <path d="M0 0 H43 V-33 H85 M43 0 v21 h20" />
              )}
              <circle r="6" />
              <text y="-14">{id(c.id)}</text>
            </g>
          ))}
        </svg>
      );
    case 8:
      return (
        <div className="stack">
          {data.attribution.map((x) => (
            <div key={x.removed}>
              − {x.removed} / {x.score} correct
              <br />
              {x.lost.length} lost · {x.recovered.length} recovered
            </div>
          ))}
        </div>
      );
    default:
      return (
        <div className="verdict">
          <span>15 / 18　→　3 / 7</span>
          <strong>Release blocked</strong>
        </div>
      );
  }
}
const labels = [
  "Original · 6 / 18",
  "Required keyword",
  "Instruction changes",
  "Approvals · Selected flags",
  "Approvals · Passes per policy",
  "Expected names · Qwen",
  "Development loss",
  "Approvals · Selected path",
  "Remove one rule",
  "Qwen · Dev → Reserved",
];
function usePosition(count: number, sticky: boolean) {
  const root = useRef<HTMLElement>(null),
    [index, set] = useState(0);
  useEffect(() => {
    const el = root.current!,
      items = Array.from(el.querySelectorAll("article"));
    let frame = 0,
      previous = 0,
      visible = false;
    function draw() {
      frame = 0;
      if (!visible) return;
      const b = el.getBoundingClientRect();
      if (previous !== b.top)
        el.style.setProperty("--direction", b.top < previous ? "1" : "-1");
      previous = b.top;
      const t = Math.min(
        1,
        Math.max(0, -b.top / Math.max(1, b.height - innerHeight)),
      );
      if (sticky) set(Math.min(count - 1, Math.floor(t * count)));
      else
        set(
          items.reduce(
            (a, e, i) =>
              e.getBoundingClientRect().top < innerHeight * 0.56 ? i : a,
            0,
          ),
        );
    }
    function queue() {
      if (visible && !frame) frame = requestAnimationFrame(draw);
    }
    const io = new IntersectionObserver(([e]) => {
      visible = e.isIntersecting;
      queue();
    });
    io.observe(el);
    window.addEventListener("scroll", queue);
    window.addEventListener("resize", queue);
    return () => {
      io.disconnect();
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll", queue);
      window.removeEventListener("resize", queue);
    };
  }, [count, sticky]);
  return { root, index };
}
export function Features({ run }: { run: Run }) {
  const { root, index } = usePosition(10, false);
  return (
    <section id="engine" className="coal features" ref={root}>
      <div>
        <h2 className="unmask">
          What changed?
          <br />
          What did it break?
        </h2>
        <p>
          Follow a recorded Qwen run and a deterministic approvals search.
          DARWIN changes the model’s instructions. The approvals agent changes
          explicit rules.
        </p>
        {steps.map(([name, copy], i) => (
          <article key={name} data-selected={i === index}>
            <h3>
              0{pad(i + 1)} / {name}
            </h3>
            <p>{copy}</p>
          </article>
        ))}
      </div>
      <div className="plate">
        <Art index={index} />
        <div key={index}>
          <small>
            0{pad(index + 1)} / {labels[index]}
          </small>
          <Diagram n={index} run={run} />
        </div>
      </div>
    </section>
  );
}
const states = [
  ["Baseline", "6 / 18 correct"],
  ["Mutation", "Schema + defaults"],
  ["Evaluation", "15 / 18 correct"],
  ["Selection", "Freeze the policy"],
  ["Regression check", "1 loss · 1 twin miss"],
  ["Reject", "Release blocked"],
];
export function Flow() {
  const { root, index } = usePosition(6, true);
  return (
    <section id="evolution" ref={root}>
      <div>
        <small>Recorded Qwen2.5 7B / Seed 11</small>
        <h2 key={index}>{states[index][1]}</h2>
        <div className="nodes">
          {states.map(([s, result], i) => (
            <div
              key={s}
              data-past={i <= index}
              aria-current={i === index ? "step" : undefined}
            >
              <b>{pad(i + 1)}</b>
              <span>{s}</span>
              <small>{result}</small>
            </div>
          ))}
        </div>
        <a href="#/lab/evolution">Explore deterministic evolution ↗</a>
      </div>
    </section>
  );
}
