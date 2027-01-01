import { useEffect, useMemo, useRef, useState } from "react";
import {
  type Run,
  type Candidate,
  id,
  lineage,
  mutant,
  status,
  title,
} from "./model.ts";
import { Autopsy } from "./Experiments";

export function tree(r: Run) {
  const y: number[] = [],
    edges: number[][] = [];
  let leaf = 0;
  function place(c: Candidate): number {
    const children = r.candidates.filter((k) => k.parent === c.id);
    for (const child of children) edges.push([c.id, child.id]);
    const positions = children.map(place);
    return (y[c.id] = positions.length
      ? (positions[0] + positions.at(-1)!) / 2
      : 45 + leaf++ * 72);
  }
  place(r.candidates[0]);
  return {
    y,
    edges,
    height: leaf * 72 + 18,
    width: Math.max(...r.candidates.map((c) => c.flags.length)) * 178 + 178,
  };
}
export function Lineage({
  run: r,
  select,
}: {
  run: Run;
  select: (c: Candidate) => void;
}) {
  const [choice, C] = useState(r.selected),
    [zoom, Z] = useState(1),
    [offset, D] = useState([0, 0]),
    [branch, B] = useState(false),
    [generation, G] = useState(""),
    [query, Q] = useState(""),
    [list, L] = useState(() => matchMedia("(max-width: 900px)").matches),
    [playing, P] = useState(false);
  const drag = useRef<{
    id: number;
    x: number;
    y: number;
    dx: number;
    dy: number;
    frame: number;
  } | null>(null);
  const svg = useRef<SVGSVGElement>(null);
  useEffect(
    () => () => {
      if (drag.current) cancelAnimationFrame(drag.current.frame);
    },
    [],
  );
  const c = r.candidates[choice],
    path = lineage(r, c),
    best = lineage(r, r.candidates[r.selected]);
  const { edges, y, height, width } = useMemo(() => tree(r), [r]);
  const visible = r.candidates.filter(
    (a) =>
      (!branch || path.includes(a) || lineage(r, a).includes(c)) &&
      (!generation || String(a.flags.length) === generation) &&
      (id(a.id) + " " + a.flags.join(" "))
        .toLowerCase()
        .includes(query.toLowerCase()),
  );
  const listRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const box = listRef.current;
    const active = box?.querySelector<HTMLElement>('[aria-pressed="true"]');
    if (box && active) box.scrollTop = active.offsetTop - (box.clientHeight - active.clientHeight) / 2;
  }, [choice, list, playing]);
  const x = (n: number) => r.candidates[n].flags.length * 178 + 89;
  const fit = () => {
    Z(1);
    D([0, 0]);
  };
  function reset() {
    fit();
    Q("");
    B(false);
    G("");
    P(false);
    C(r.selected);
  }
  useEffect(() => {
    if (!playing) return;
    const t = setTimeout(() => {
      const next = best[path.length];
      if (next) C(next.id);
      else P(false);
    }, 1000);
    return () => clearTimeout(t);
  }, [choice, playing]);
  const choose = (n: number) => {
    P(false);
    C(n);
  };
  return (
    <div className="lineagePanel">
      <div className="row tools lineageTools">
        <input
          type="search"
          aria-label="Search candidates"
          placeholder="Candidate or flag"
          value={query}
          onChange={(e) => Q(e.target.value)}
        />
        <select
          aria-label="Generation filter"
          value={generation}
          onChange={(e) => G(e.target.value)}
        >
          <option value="">All generations</option>
          {[...new Set(r.candidates.map((a) => a.flags.length))].map((g) => (
            <option key={g} value={g}>
              G{g}
            </option>
          ))}
        </select>
        <button aria-pressed={branch} onClick={() => B(!branch)}>
          Isolate branch
        </button>
        <button onClick={() => L(!list)}>{list ? "Tree" : "List"}</button>
        <button
          onClick={() => {
            if (playing) {
              P(false);
              return;
            }
            reset();
            C(0);
            P(true);
          }}
        >
          {playing ? "Pause" : "Replay lineage"}
        </button>
        <button onClick={reset}>Reset</button>
      </div>
      {!visible.length ? (
        <p>No matching candidates. Reset to view the full population.</p>
      ) : list ? (
        <div className="versionList" ref={listRef} aria-label="Candidate list" role="group">
          {visible.map(a => (
            <button key={a.id} aria-pressed={c === a} onClick={() => choose(a.id)}>
              <span>{id(a.id)} · G{a.flags.length}</span>
              <span>{title(mutant(r,a))}{a.parent !== null && <small>From {id(a.parent)}</small>}</span>
              <span>{a.passed}/{r.size}<small>{status(r,a)}</small></span>
            </button>
          ))}
        </div>
      ) : (
        <>
          <div
            className="tree"
            onPointerDown={(e) => {
              if (
                drag.current ||
                !e.isPrimary ||
                e.button !== 0 ||
                (e.target as Element).closest('[role="button"]')
              )
                return;
              e.currentTarget.setPointerCapture(e.pointerId);
              drag.current = {
                id: e.pointerId,
                x: e.clientX,
                y: e.clientY,
                dx: 0,
                dy: 0,
                frame: 0,
              };
            }}
            onPointerMove={(e) => {
              const d = drag.current;
              if (!d || d.id !== e.pointerId) return;
              d.dx = e.clientX - d.x;
              d.dy = e.clientY - d.y;
              if (!d.frame)
                d.frame = requestAnimationFrame(() => {
                  d.frame = 0;
                  if (svg.current)
                    svg.current.style.translate =
                      offset[0] + d.dx + "px " + (offset[1] + d.dy) + "px";
                });
            }}
            onLostPointerCapture={(e) => {
              const d = drag.current;
              if (!d || d.id !== e.pointerId) return;
              drag.current = null;
              cancelAnimationFrame(d.frame);
              if (svg.current)
                svg.current.style.translate =
                  offset[0] + d.dx + "px " + (offset[1] + d.dy) + "px";
              D(([x, y]) => [x + d.dx, y + d.dy]);
            }}
          >
            <svg
              ref={svg}
              viewBox={"0 0 " + width + " " + height}
              style={{
                translate: offset[0] + "px " + offset[1] + "px",
                scale: String(zoom),
              }}
              aria-label="Agent family tree"
            >
              {edges.map(
                ([a, b]) =>
                  visible.includes(r.candidates[b]) &&
                  visible.includes(r.candidates[a]) && (
                    <path
                      key={b}
                      d={
                        "M" +
                        x(a) +
                        " " +
                        y[a] +
                        " H" +
                        (x(a) + 89) +
                        " V" +
                        y[b] +
                        " H" +
                        x(b)
                      }
                      fill="none"
                      stroke={
                        path.includes(r.candidates[b])
                          ? "var(--green)"
                          : "var(--muted)"
                      }
                      strokeWidth={path.includes(r.candidates[b]) ? 3 : 1}
                    />
                  ),
              )}
              {visible.map((a) => (
                <g
                  key={a.id}
                  tabIndex={0}
                  role="button"
                  aria-label={"Inspect " + id(a.id)}
                  onKeyDown={(e) => {
                    if (["Enter", " "].includes(e.key)) {
                      e.preventDefault();
                      choose(a.id);
                    }
                  }}
                  onClick={() => choose(a.id)}
                  transform={"translate(" + x(a.id) + " " + y[a.id] + ")"}
                >
                  <rect
                    width="144"
                    height="50"
                    x="-72"
                    y="-25"
                    rx="7"
                    fill={c === a ? "var(--ink)" : "var(--paper)"}
                    stroke={
                      !a.eligible
                        ? "var(--red)"
                        : best.includes(a)
                          ? "var(--green)"
                          : "#999"
                    }
                    strokeWidth={c === a ? 3 : 1}
                  />
                  <text
                    textAnchor="middle"
                    fill={c === a ? "var(--paper)" : "var(--ink)"}
                    fontSize="13"
                  >
                    <tspan x="0" y="-4">
                      {id(a.id)} · G{a.flags.length}
                    </tspan>
                    <tspan x="0" y="13">
                      {best.includes(a) ? "• " : ""}
                      {status(r, a)} {a.passed}/{r.size}
                    </tspan>
                  </text>
                </g>
              ))}
            </svg>
          </div>
          <div className="row">
            <button
              aria-label="Zoom out"
              onClick={() => Z(Math.max(0.6, zoom - 0.4))}
            >
              −
            </button>
            <button
              aria-label="Zoom in"
              onClick={() => Z(Math.min(5, zoom + 0.4))}
            >
              +
            </button>
            <button onClick={fit}>Fit view</button>
            <small>
              • Selected lineage / Drag to pan / List for larger labels
            </small>
          </div>
        </>
      )}
      <div className="row tools">
        {path.map((a) => (
          <button
            key={a.id}
            aria-pressed={a === c}
            onClick={() => choose(a.id)}
          >
            {id(a.id)} / {title(mutant(r, a))}
          </button>
        ))}
      </div>
      <button className="solid" onClick={() => select(c)}>
        Inspect {id(c.id)} ↗
      </button>
    </div>
  );
}
export function Extinction({
  run: r,
  inspect,
}: {
  run: Run;
  inspect: (c: Candidate) => void;
}) {
  const [query, Q] = useState(""),
    [category, F] = useState(""),
    [compare, S] = useState(r.selected),
    [selected, C] = useState(-1);
  const rejected = r.candidates.filter((c) => !c.eligible);
  const matches = rejected.filter(
    (c) =>
      (!category ||
        (category === "critical"
          ? c.blockers.length
          : c.losses.some((k) => k.startsWith(category + "/")))) &&
      [id(c.id), ...c.flags, ...c.losses]
        .join(" ")
        .toLowerCase()
        .includes(query.toLowerCase()),
  );
  const chosen = matches.find((c) => c.id === selected) ?? matches[0];
  return (
    <div className="grid archive">
      <div>
        <div className="row tools">
          <input
            type="search"
            value={query}
            placeholder="Search rejected versions"
            aria-label="Search rejected policies"
            onChange={(e) => Q(e.target.value)}
          />
          <select
            aria-label="Failure category"
            value={category}
            onChange={(e) => F(e.target.value)}
          >
            <option value="">All failures</option>
            <option value="critical">Critical losses</option>
            {[
              ...new Set(
                rejected.flatMap((c) => c.losses.map((k) => k.split("/")[0])),
              ),
            ].map((f) => (
              <option key={f}>{f}</option>
            ))}
          </select>
        </div>
        {matches.map((a) => (
          <button
            key={a.id}
            className="step"
            aria-pressed={chosen === a}
            onClick={() => C(a.id)}
          >
            <span>{id(a.id)}</span>G{a.flags.length} / {title(mutant(r, a))}
            <span>
              {a.passed}/{r.size} ×
            </span>
          </button>
        ))}
        {!chosen && (
          <p>
            {rejected.length
              ? "No matches for these filters."
              : "No rejected policies in this run."}
          </p>
        )}
      </div>
      {chosen && (
        <div>
          <div className="row tools">
            <label>
              Compare against
              <select value={compare} onChange={(e) => S(+e.target.value)}>
                {r.candidates
                  .filter((c) => c.eligible)
                  .map((a) => (
                    <option key={a.id} value={a.id}>
                      {id(a.id)} / {status(r, a)}
                    </option>
                  ))}
              </select>
            </label>
            <button onClick={() => inspect(chosen)}>Open autopsy ↗</button>
          </div>
          <Autopsy run={r} c={chosen} compare={r.candidates[compare]} />
        </div>
      )}
    </div>
  );
}
