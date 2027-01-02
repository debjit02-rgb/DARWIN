import { useEffect, useState, useRef, useLayoutEffect } from "react";
import { type Run, pad, id, lineage } from "./model";
import data from "./study.json";

const steps = [
  [
    "Baseline analysis",
    "Which arguments must a caller supply? With the original prompt, Qwen gets 6 of 18 Python signatures exactly right. DARWIN saves each answer so it can detect a regression even when the total score rises.",
  ],
  [
    "Failure detection",
    "The caller now has to supply revision as a keyword. Qwen still lists only policy. Comparing the two versions of run isolates the mistake to the new required argument.",
  ],
  [
    "Prompt mutation",
    "The revised prompt asks Qwen for a structured list of names and tells it to skip parameters with defaults. On the same 18 signatures, exact matches rise from 6 to 15.",
  ],
  [
    "Structured configuration",
    "For the approvals task, each flag switches a rule on or off. A new candidate copies its parent’s settings and enables one more rule, so the comparison isolates a single change.",
  ],
  [
    "Fitness evaluation",
    "Two policies can pass the same number of cases and fail on different inputs. DARWIN checks which groups pass in full and which earlier successes were lost. A smaller policy wins a tie.",
  ],
  [
    "Twin testing",
    "Compare two versions of the same signature. With revision=None, callers can omit revision. Remove the default and callers must supply it. Qwen gets the first version right and misses the second.",
  ],
  [
    "Regression detection",
    "The original prompt correctly identifies data as required by statistics.quantiles. The revised prompt returns an empty list. The higher score hides one broken case alongside ten fixes.",
  ],
  [
    "Genetic inheritance",
    "Trace the selected approvals policy back to its starting rules. Each point represents a tested policy. Compare it with its parent to see which rule changed and how many cases passed.",
  ],
  [
    "Failure memory",
    "The recorded study links the quantiles failure to a specific instruction. Removing the rule about defaults fixes that case but loses five other correct answers. The case history makes that trade-off visible.",
  ],
  [
    "Release selection",
    "After the prompt was frozen, Qwen improved from 0 to 3 exact matches on 7 reserved signatures. DARWIN blocked release because one earlier success regressed and only 11 of 12 twin checks passed.",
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
  const target = useRef(index);
  const refresh = useRef<() => void>(undefined);
  useLayoutEffect(() => {
    target.current = index;
    refresh.current?.();
  }, [index]);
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
    // Keep the same particles and camera across steps. Even a reversal starts
    // from the last painted coordinates, never from an unseen destination.
    const points = compact ? null : new Float32Array(6500 * 3);
    const origin = points?.slice();
    let shape = -1,
      changed = -Infinity;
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
      const elapsed = now - last;
      if (compact && elapsed < 1000 / 16 && !mq.matches) return;
      if (shape !== target.current) {
        if (points && shape !== -1) {
          origin!.set(points);
          changed = now;
        }
        shape = target.current;
      }
      const p = mq.matches ? 1 : Math.min(1, (now - changed) / 680);
      const mix = p * p * (3 - 2 * p);
      last = now;
      angle +=
        (aim - angle) *
        (compact ? 0.14 : 1 - Math.exp(-Math.min(elapsed, 50) / 180));
      const t = mq.matches ? 0 : now * 0.00055,
        rot = 0.48 * sin(t) + angle;
      const c = cos(rot),
        s = sin(rot);
      depth.fill(-3);
      for (let i = 0; i < 6500; i++) {
        let [x, y, z] = surface(
          shape,
          (i % 100) / 100,
          Math.floor(i / 100) / 64,
          t,
        );
        if (points && origin) {
          const j = i * 3;
          if (mix < 1) {
            x = origin[j] + (x - origin[j]) * mix;
            y = origin[j + 1] + (y - origin[j + 1]) * mix;
            z = origin[j + 2] + (z - origin[j + 2]) * mix;
          }
          points[j] = x;
          points[j + 1] = y;
          points[j + 2] = z;
        }
        const X = Math.round((0.5 + 0.38 * (x * c - z * s)) * cols),
          Y = Math.round(rows * (0.5 + 0.39 * y + 0.065 * z));
        if (X >= 0 && X < cols && Y >= 0 && Y < rows)
          depth[X + Y * cols] = Math.max(depth[X + Y * cols], z * c + x * s);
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
    refresh.current = () => {
      if (mq.matches) start();
    };
    io.observe(el);
    document.addEventListener("visibilitychange", start);
    mq.addEventListener("change", start);
    el.addEventListener("pointermove", move);
    return () => {
      refresh.current = undefined;
      io.disconnect();
      cancelAnimationFrame(frame);
      document.removeEventListener("visibilitychange", start);
      mq.removeEventListener("change", start);
      el.removeEventListener("pointermove", move);
    };
  }, [compact]);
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
  const plate = useRef<HTMLDivElement>(null);
  const weights = useRef(labels.map((_, i) => Number(i === 0)));
  useLayoutEffect(() => {
    // Resume from the last painted blend even when scrolling reverses mid-fade.
    const cards = plate.current!.querySelectorAll<HTMLElement>(":scope > div");
    const from = weights.current.slice();
    const snap =
      from[index] === 1 ||
      matchMedia("(prefers-reduced-motion: reduce)").matches;
    const duration = from.some((w) => w > 0 && w < 1) ? 280 : 440;
    const start = performance.now();
    let frame = 0;
    function blend(now: number) {
      const t = snap ? 1 : Math.min(1, Math.max(0, (now - start) / duration));
      const progress = t * t * (3 - 2 * t);
      cards.forEach((card, i) => {
        if (!from[i] && i !== index && !card.style.display) return;
        const weight = from[i] * (1 - progress) + (i === index ? progress : 0);
        weights.current[i] = weight;
        card.style.opacity = String(weight);
        card.style.display = weight || i === index ? "block" : "none";
      });
      if (t < 1) frame = requestAnimationFrame(blend);
    }
    blend(start);
    return () => cancelAnimationFrame(frame);
  }, [index]);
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
              <span>0{pad(i + 1)} /</span> {name}
            </h3>
            <p>{copy}</p>
          </article>
        ))}
      </div>
      <div className="plate" ref={plate}>
        <Art index={index} />
        {labels.map((label, n) => (
          <div
            key={label}
            aria-hidden={n !== index}
            data-side={n < index ? "above" : "below"}
          >
            <small>
              0{pad(n + 1)} / {label}
            </small>
            <Diagram n={n} run={run} />
          </div>
        ))}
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
