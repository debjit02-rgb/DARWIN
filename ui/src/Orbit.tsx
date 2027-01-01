import { useEffect, useRef, useState } from "react";
import { pad } from "./model.ts";
import { rings, heroFrame, stageAt, approach } from "./orbitMotion.ts";
import { getAtlas, paint, genome } from "./ringAtlas.ts";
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
type Options = {
  active: number;
  flip: number;
  paused: boolean;
  inspecting: boolean;
};

function mountOrbit(el: HTMLDivElement, onHover: (stage: number) => void) {
  const canvas = el.querySelector("canvas")!;
  const ctx = canvas.getContext("2d", { alpha: false })!;
  const section = el.closest<HTMLElement>(".intro");
  const layers = section ? genome() : null;
  const paper = section?.querySelector<HTMLElement>(".paper");
  const reveal = section?.querySelector<HTMLElement>(".revealScore");
  const portal = el.querySelector<HTMLElement>(".portal");
  const info = el.querySelector<HTMLElement>(".orbitInfo");
  const horizon = el.parentElement!.classList.contains("horizon");
  const mq = matchMedia("(prefers-reduced-motion: reduce)");
  const angles = rings.map((r) => r.start);
  let options: Options = {
    active: -1,
    flip: -1,
    paused: false,
    inspecting: false,
  };
  let atlas: Awaited<ReturnType<typeof getAtlas>> | undefined;
  let width = 0,
    height = 0,
    ratio = 1,
    start = 0,
    travel = 1;
  let frame = 0,
    last = 0,
    visible = false,
    disposed = false;
  let dx = 0,
    dy = 0,
    targetX = 0,
    targetY = 0,
    previousProgress = -1;
  let geometry = heroFrame(0, 0, 0);
  let pointer: { x: number; y: number } | undefined;
  let hover = -1;
  function highlight(next: number) {
    if (next !== hover) onHover((hover = next));
  }
  function locate(x: number, y: number) {
    const { x: cx, y: cy, scale, hole } = geometry;
    if (!scale || Math.hypot(x - width / 2, y - height / 2) < hole) return -1;
    if (layers && geometry.split < 1) {
      const r = Math.hypot(x - cx - dx, y - cy - dy) / scale;
      return r > 530 ? -1 : Math.max(0, Math.min(6, Math.floor((r - 160) / 38)));
    }
    return stageAt(Math.hypot(x - cx - dx, y - cy - dy) / scale);
  }
  function schedule() {
    if (
      visible &&
      !document.hidden &&
      !frame &&
      !disposed &&
      atlas &&
      width &&
      height
    )
      frame = requestAnimationFrame(render);
  }
  function measure() {
    width = el.clientWidth;
    height = el.clientHeight;
    if (!width || !height) return;
    ratio = Math.min(
      devicePixelRatio,
      2,
      Math.sqrt(2400000 / (width * height)),
    );
    if (section) {
      start = section.getBoundingClientRect().top + window.scrollY;
      travel = Math.max(1, section.offsetHeight - height);
      portal!.style.width = Math.max(width, height) * 2 + "px";
    }
    previousProgress = -1;
    schedule();
  }
  function render(now: number) {
    frame = 0;
    if (!visible || document.hidden || !width || !height) return;
    const dt = last ? Math.min(50, now - last) : 0;
    last = now;
    const moving = !options.paused && !mq.matches;
    const progress =
      section && !mq.matches
        ? Math.min(1, Math.max(0, (window.scrollY - start) / travel))
        : 0;
    if (progress !== previousProgress) {
      previousProgress = progress;
      const g = (geometry = heroFrame(width, height, progress));
      if (section) {
        const shift = -100 * g.split + "%";
        paper!.style.transform = g.mobile
          ? "translate3d(0," + shift + ",0)"
          : "translate3d(" + shift + ",0,0)";
        info!.style.transform = "translate3d(" + g.left + "px,0,0)";
        if (reveal) {
          const amount = Math.max(
            0,
            Math.min(1, (g.hole / Math.min(width, height) - 0.3) / 0.22),
          );
          reveal.style.opacity = String(amount);
          reveal.style.transform = "translateY(" + (1 - amount) * 24 + "px)";
        }
        portal!.style.transform =
          "translate(-50%,-50%) scale(" +
          g.hole / Math.max(width, height) +
          ")";
      } else {
        g.x = width / 2;
        g.y = horizon ? 0 : height / 2;
        g.scale = (horizon ? Math.max(1.7 * width, 900) : 1.47 * width) / 1080;
        g.left = g.top = 0;
      }
    }
    const { x, y, scale, turn, hole, left, top } = geometry;
    if (hole >= Math.hypot(width, height) / 2) {
      last = 0;
      return;
    }
    if (pointer) {
      const { x: px, y: py } = pointer;
      targetX = 18 * ((px - left) / (width - left) - 0.5);
      targetY = 18 * ((py - top) / (height - top) - 0.5);
      if (section && !options.inspecting) highlight(locate(px, py));
      pointer = undefined;
    }
    if (moving) {
      dx = approach(dx, targetX, dt);
      dy = approach(dy, targetY, dt);
      rings.forEach(({ stage, speed }, j) => {
        if (stage !== options.active)
          angles[j] +=
            ((speed * dt) / 1000) * (options.flip === stage ? -1 : 1);
      });
    } else if (mq.matches) dx = dy = 0;
    if (canvas.width !== Math.round(width * ratio))
      canvas.width = Math.round(width * ratio);
    if (canvas.height !== Math.round(height * ratio))
      canvas.height = Math.round(height * ratio);
    if (layers && geometry.split < 1) {
      ctx.resetTransform();
      ctx.fillStyle = "#101011";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.save();
      ctx.translate((x + dx) * ratio, (y + dy) * ratio);
      const size = 1080 * scale * ratio;
      ctx.globalCompositeOperation = "lighter";
      layers.forEach((layer, i) => {
        const j = i * 3;
        ctx.save();
        ctx.rotate(turn + (angles[j] - rings[j].start) * .38);
        ctx.globalAlpha = options.active < 0 ? .88 : options.active === i ? 1 : .38;
        ctx.drawImage(layer, -size/2, -size/2, size, size);
        ctx.restore();
      });
      ctx.restore();
      ctx.globalAlpha = geometry.split;
    }
    if (!layers || geometry.split > 0) paint(
      ctx,
      atlas!,
      angles,
      options.active,
      (x + dx) * ratio,
      (y + dy) * ratio,
      scale * ratio,
      turn,
      0,
      0,
      Math.max(0, hole - Math.hypot(dx, dy)) * ratio,
    );
    ctx.globalAlpha = 1;
    if (moving) schedule();
    else last = 0;
  }
  function leave() {
    pointer = undefined;
    targetX = targetY = 0;
    highlight(-1);
  }
  function scroll() {
    if (!visible) return;
    leave();
    schedule();
  }
  function visibility() {
    last = 0;
    if (!visible || document.hidden) {
      cancelAnimationFrame(frame);
      frame = 0;
    } else schedule();
  }
  const io = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    visibility();
  });
  const ro = new ResizeObserver(measure);
  io.observe(el);
  ro.observe(el);
  if (section) {
    ro.observe(section);
    window.addEventListener("scroll", scroll, { passive: true });
  }
  document.addEventListener("visibilitychange", visibility);
  mq.addEventListener("change", measure);
  window.addEventListener("resize", measure);
  getAtlas(stages).then((value) => {
    atlas = value;
    schedule();
  });
  return {
    update(next: Options) {
      options = next;
      schedule();
    },
    move(x: number, y: number) {
      pointer = { x, y };
      schedule();
    },
    leave,
    locate,
    dispose() {
      disposed = true;
      cancelAnimationFrame(frame);
      io.disconnect();
      ro.disconnect();
      document.removeEventListener("visibilitychange", visibility);
      mq.removeEventListener("change", measure);
      window.removeEventListener("resize", measure);
      window.removeEventListener("scroll", scroll);
    },
  };
}

export function Orbit({ hero = false }: { hero?: boolean }) {
  const root = useRef<HTMLDivElement>(null);
  const controller = useRef<ReturnType<typeof mountOrbit> | null>(null);
  const [hover, H] = useState(-1),
    [open, O] = useState(-1),
    [paused, P] = useState(false),
    [flip, F] = useState(-1);
  const active = open >= 0 ? open : hover;
  useEffect(() => {
    const instance = (controller.current = mountOrbit(root.current!, H));
    return () => {
      instance.dispose();
      controller.current = null;
    };
  }, []);
  useEffect(() => {
    controller.current?.update({
      active,
      flip,
      paused: paused || open >= 0,
      inspecting: open >= 0,
    });
  }, [active, flip, paused, open]);
  return (
    <div
      ref={root}
      className={hero ? "orbit interactive" : "orbit"}
      onKeyDown={(e) => {
        if (e.key === "Escape") O(-1);
      }}
    >
      <canvas
        className="dial"
        aria-hidden="true"
        onPointerMove={(e) => {
          if (e.pointerType === "mouse" && open < 0)
            controller.current?.move(
              e.nativeEvent.offsetX,
              e.nativeEvent.offsetY,
            );
        }}
        onPointerLeave={() => controller.current?.leave()}
        onClick={
          hero
            ? (e) =>
                O(
                  controller.current?.locate(
                    e.nativeEvent.offsetX,
                    e.nativeEvent.offsetY,
                  ) ?? -1,
                )
            : undefined
        }
      />
      {hero && (
        <>
          <div className="orbitKeys">
            <button
              onClick={() => P(!paused)}
              aria-label={paused ? "Resume orbit" : "Pause orbit"}
            >
              <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
                <path fill="currentColor" d={paused ? "M3 1 15 8 3 15Z" : "M4 2h3v12H4zM9 2h3v12H9z"} />
              </svg>
            </button>
            <button
              onClick={() => O(open < 0 ? 0 : -1)}
              aria-expanded={open >= 0}
              aria-label="Inspect orbit"
            >
              {open >= 0 ? "−" : "+"}
            </button>
          </div>
          <div className="orbitInfo">
            <div className="orbitMeta mono">Explore the orbit · 07 stages</div>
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
          </div>
          <div className="portal" />
        </>
      )}
    </div>
  );
}
