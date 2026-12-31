import { useEffect, useId, useRef, useState, memo } from "react";
import { pad } from "./model.ts";
const stages = [
  [
    "Baseline agent",
    "Start with the unchanged policy and record its answers.",
    "V00 / BASELINE",
  ],
  [
    "Agent genome",
    "Each flag changes one behavior in a deterministic policy.",
    "INHERITANCE / FLAGS",
  ],
  [
    "Behavioral mutations",
    "A child adds one flag to its parent.",
    "MUTATION / CANDIDATE",
  ],
  [
    "Evaluation families",
    "Related inputs stay on the same side of the evaluation split.",
    "TWIN TEST / FITNESS",
  ],
  [
    "Regression detection",
    "Compare each answer with the baseline. A new critical loss disqualifies a child.",
    "REGRESSION CHECK / VETO",
  ],
  [
    "Natural selection",
    "Expand eligible parents in rank order while calls remain.",
    "SELECTION / SURVIVAL",
  ],
  [
    "Champion lineage",
    "Trace each inherited flag back to the baseline.",
    "CHAMPION / DARWIN",
  ],
];
export function Mark() {
  return (
    <svg className="mark" viewBox="0 0 32 32" aria-hidden="true">
      {[3, 6, 9, 12, 15].map((r, i) => (
        <circle
          key={i}
          cx="16"
          cy="16"
          r={r}
          stroke="currentColor"
          strokeWidth={i === 0 ? 3 : 1.4}
          fill="none"
          strokeDasharray={i ? "1.4 1.8" : ""}
        />
      ))}
    </svg>
  );
}
const Dial = memo(function Dial({
  active = -1,
  flip = -1,
}: {
  active?: number;
  flip?: number;
}) {
  const uid = useId();
  return (
    <svg viewBox="-540 -540 1080 1080" className="dial" aria-hidden="true">
      {Array.from({ length: 26 }, (_, j) => {
        const i = j % 21,
          s = Math.floor(i / 3),
          r = 24 + j * 20,
          len = 2 * Math.PI * r,
          fs = 9 + j * 0.35;
        const word =
          (j % 3 === 0 ? stages[s][2] : stages[s][0].toUpperCase()) +
          "  ·  DARWIN  /  ";
        const span = len * (0.43 + 0.51 * (0.5 + 0.5 * Math.sin(j * 8.91)));
        const label = word
          .repeat(Math.ceil(span / (fs * 0.6 * word.length)))
          .slice(0, Math.floor(span / (fs * 0.61)));
        const pathId = uid + "r" + j;
        return (
          <g
            key={j}
            transform={"rotate(" + (j * 137 + 20) + ")"}
            className={active === s ? "lit" : ""}
          >
            <circle
              r={r}
              stroke="currentColor"
              opacity=".29"
              strokeWidth="1"
              fill="none"
              strokeDasharray=".9 8"
            />
            <path
              id={pathId}
              fill="none"
              d={
                "M0 -" +
                r +
                "a" +
                r +
                " " +
                r +
                " 0 1 1 0 " +
                2 * r +
                "a" +
                r +
                " " +
                r +
                " 0 1 1 0 " +
                -2 * r
              }
            />
            <g
              className="revolve"
              style={{
                animationDuration: 65 + j * 4 + (j % 4) * 15 + "s",
                animationDirection:
                  (j % 4 === 0) !== (s === flip) ? "reverse" : "normal",
                animationPlayState: s === active ? "paused" : undefined,
              }}
            >
              <text
                fontSize={fs}
                fill="currentColor"
                style={{ opacity: 0.74 + 0.24 * Math.sin(j * 0.8) }}
                dy={fs * 0.34}
              >
                <textPath
                  href={"#" + pathId}
                  textLength={span}
                  lengthAdjust="spacingAndGlyphs"
                >
                  {label}
                </textPath>
              </text>
            </g>
          </g>
        );
      })}
      <circle r="4" fill="currentColor" />
    </svg>
  );
});
export function Orbit({ hero = false }: { hero?: boolean }) {
  const root = useRef<HTMLDivElement>(null);
  const [hover, H] = useState(-1),
    [open, O] = useState(-1),
    [paused, P] = useState(false),
    [flip, F] = useState(-1);
  useEffect(() => {
    const el = root.current!,
      section = el.closest<HTMLElement>(".intro");
    const io = new IntersectionObserver(([e]) =>
      el.classList.toggle("off", !e.isIntersecting),
    );
    io.observe(el);
    const mq = matchMedia("(prefers-reduced-motion: reduce)");
    function update() {
      if (!section) return;
      const b = section.getBoundingClientRect(),
        h = innerHeight;
      if (b.bottom < 0 || b.top > h) return;
      const p = mq.matches
        ? 0
        : Math.min(
            1,
            Math.max(
              0,
              -b.top /
                (b.height - section.firstElementChild!.clientHeight || h),
            ),
          );
      const set = (k: string, v: number) =>
        section.style.setProperty("--" + k, String(v));
      set("p", Math.min(1, p * 2.1));
      set("scale", 1 + 2.4 * p * p);
      set("turn", p * 45);
      set("hole", Math.pow(Math.max(0, (p - 0.48) / 0.52), 2) * 84);
    }
    update();
    if (section) {
      window.addEventListener("scroll", update, { passive: true });
      window.addEventListener("resize", update);
      mq.addEventListener("change", update);
    }
    return () => {
      io.disconnect();
      window.removeEventListener("scroll", update);
      window.removeEventListener("resize", update);
      mq.removeEventListener("change", update);
    };
  }, []);
  const active = open >= 0 ? open : hover;
  function locate(x: number, y: number) {
    const dial = root.current!.querySelector("svg.dial") as SVGSVGElement;
    const matrix = dial.getScreenCTM();
    if (!matrix) return 0;
    const pt = new DOMPoint(x, y).matrixTransform(matrix.inverse());
    const radius = Math.hypot(pt.x, pt.y);
    return Math.floor((Math.max(0, Math.round((radius - 24) / 20)) % 21) / 3);
  }
  return (
    <div
      ref={root}
      className={
        "orbit " +
        (paused || open >= 0 ? "paused " : "") +
        (hero ? "interactive" : "")
      }
      onPointerMove={(e) => {
        const b = e.currentTarget.getBoundingClientRect();
        e.currentTarget.style.setProperty(
          "--dx",
          ((e.clientX - b.x) / b.width - 0.5) * 18 + "px",
        );
        e.currentTarget.style.setProperty(
          "--dy",
          ((e.clientY - b.y) / b.height - 0.5) * 18 + "px",
        );
        if (hero && e.pointerType === "mouse" && open < 0)
          H(
            (e.target as Element).closest(".rotor")
              ? locate(e.clientX, e.clientY)
              : -1,
          );
      }}
      onPointerLeave={() => H(-1)}
      onKeyDown={(e) => {
        if (e.key === "Escape") O(-1);
      }}
    >
      <div
        className="rotor"
        onClick={hero ? (e) => O(locate(e.clientX, e.clientY)) : undefined}
      >
        <Dial active={active} flip={flip} />
      </div>
      {hero && (
        <>
          <div className="orbitMeta mono">Illustration / 07 stages</div>
          <div className="orbitKeys">
            <button
              onClick={() => P(!paused)}
              aria-label={paused ? "Resume orbit" : "Pause orbit"}
            >
              {paused ? "▷" : "Ⅱ"}
            </button>
            <button
              onClick={() => O(open < 0 ? 0 : -1)}
              aria-expanded={open >= 0}
              aria-label="Inspect orbit"
            >
              {open >= 0 ? "−" : "+"}
            </button>
          </div>
          {active >= 0 && (
            <div className={"readout " + (open < 0 ? "tip" : "")}>
              <span className="mono">
                {pad(active + 1)} / {stages[active][0]}
              </span>
              {open >= 0 && (
                <>
                  <p>{stages[active][1]}</p>
                  <div className="row">
                    <button
                      onClick={() => O((open + 6) % 7)}
                      aria-label="Previous ring"
                    >
                      ←
                    </button>
                    <button
                      onClick={() => O((open + 1) % 7)}
                      aria-label="Next ring"
                    >
                      →
                    </button>
                    <button onClick={() => F(flip === open ? -1 : open)}>
                      {flip === open ? "Restore" : "Reverse"}
                    </button>
                    <button onClick={() => O(-1)}>Close</button>
                  </div>
                </>
              )}
            </div>
          )}
          <div className="portal" />
        </>
      )}
    </div>
  );
}
