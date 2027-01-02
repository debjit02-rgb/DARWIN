import { useState, useRef, useEffect } from "react";
import type { Run } from "./model";
import engine from "../../evolve.py?raw";
import model from "./model.ts?raw";
import sample from "./study.json";
const files = [
  { path: "evolve.py", source: engine, start: 85, end: 159 },
  { path: "ui/src/model.ts", source: model, start: 1, end: 49 },
  {
    path: "ui/src/study.json",
    source: JSON.stringify(
      { genes: sample.genes, blocked: sample.blocked },
      null,
      2,
    ),
    start: 1,
    end: 20,
  },
];
const snippets = files.map((f) =>
  f.path.endsWith("json")
    ? f.source
    : f.source
        .split("\n")
        .slice(f.start - 1, f.end)
        .join("\n"),
);
function highlight(s: string) {
  return s
    .split(
      /(#.*|"[^"]*"|\b(?:def|return|for|if|else|in|and|not|type|export|const|while|lambda|True|False|None|number|string|boolean|\d+)\b)/g,
    )
    .map((p, i) =>
      i % 2 ? (
        <span
          key={i}
          className={
            p.startsWith("#")
              ? "comment"
              : p.startsWith('"')
                ? "literal"
                : "keyword"
          }
        >
          {p}
        </span>
      ) : (
        p
      ),
    );
}
export function Explorer({ runs }: { runs: Run[] }) {
  const [file, setFile] = useState(0),
    [command, setCommand] = useState("run"),
    [task, select] = useState(0),
    [visible, toggle] = useState(true),
    [filter, setFilter] = useState(""),
    [tick, replay] = useState(0);
  const search = useRef<HTMLInputElement>(null),
    editor = useRef<HTMLPreElement>(null);
  const run = runs[task],
    winner = run.candidates[run.selected],
    hold = run.reserved;
  const output: Record<string, string[]> = {
    help: [
      "ls   ·   policy   ·   run   ·   clear",
      "This terminal only reads packaged recordings.",
    ],
    ls: files.map((f) => f.path),
    policy: [JSON.stringify(run.policy)],
    run: [
      "01  Baseline   " +
        run.candidates[0].passed +
        "/" +
        run.size +
        " development",
      "02  Search     " +
        run.candidates.length +
        " policies · " +
        run.calls +
        "/" +
        run.budget +
        " predictions",
      "03  Selected   " + winner.flags.join(" + "),
      "04  Result     " +
        winner.passed +
        "/" +
        run.size +
        " development · " +
        hold.selected +
        "/" +
        hold.size +
        " reserved",
    ],
    clear: [],
  };
  useEffect(() => {
    function shortcut(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "j") {
        e.preventDefault();
        toggle((x) => !x);
      }
    }
    const parent = search.current!.closest("section")!;
    parent.addEventListener("keydown", shortcut);
    return () => parent.removeEventListener("keydown", shortcut);
  }, []);
  function execute(s: string) {
    setCommand(s.trim().toLowerCase());
    replay((x) => x + 1);
    toggle(true);
  }
  function item(i: number) {
    const f = files[i];
    return (
      <button
        aria-pressed={file === i}
        key={i}
        onClick={() => {
          setFile(i);
          editor.current?.scrollTo(0, 0);
        }}
      >
        {f.path.split("/").pop()}
      </button>
    );
  }
  const matches = files
    .map((f, i) =>
      f.path.toLowerCase().includes(filter.toLowerCase()) ? i : -1,
    )
    .filter((i) => i >= 0);
  return (
    <section id="architecture">
      <div className="machine">
        <header>
          <div>
            {["Approvals", "Python"].map((s, i) => (
              <button
                key={s}
                onClick={() => {
                  select(i * 3);
                  execute("run");
                }}
                aria-pressed={i * 3 === task}
              >
                {s}
              </button>
            ))}
          </div>
          <span>DARWIN / Public source excerpts</span>
          <button aria-expanded={visible} onClick={() => toggle(!visible)}>
            Terminal ⌘ J
          </button>
        </header>
        <div className="filePane">
          <aside>
            <input
              type="search"
              aria-label="Search files"
              placeholder="Find files"
              ref={search}
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
            />
            {matches.includes(0) && item(0)}
            {matches.some((i) => i > 0) && (
              <details open>
                <summary>ui / src</summary>
                {matches.filter((i) => i > 0).map(item)}
              </details>
            )}
            {!matches.length && "No files"}
          </aside>
          <div>
            <header>
              {files[file].path} · {file === 2 ? "Selected fields" : "Excerpt"}{" "}
              <a
                href={
                  "https://github.com/debjit02-rgb/DARWIN/blob/5cc2a64c14784c29da77119edfcfa65652c9185e/" +
                  files[file].path
                }
              >
                Full file ↗
              </a>
            </header>
            <pre tabIndex={0} ref={editor}>
              {snippets[file].split("\n").map((s, i) => (
                <div
                  key={i}
                  data-hot={file === 0 && /losses =|eligible=|winner =/.test(s)}
                >
                  <i>{file === 2 ? "·" : i + files[file].start}</i>
                  {highlight(s)}
                </div>
              ))}
            </pre>
            {visible && (
              <div className="console">
                <header>
                  Replay
                  {["run", "policy", "ls", "help"].map((s) => (
                    <button onClick={() => execute(s)} key={s}>
                      {s}
                    </button>
                  ))}
                </header>
                <div key={tick}>
                  {(Object.hasOwn(output, command)
                    ? output[command]
                    : ["Unknown command. Type help."]
                  ).map((s, i) => (
                    <div key={i} style={{ animationDelay: i * 0.2 + "s" }}>
                      {s}
                    </div>
                  ))}
                </div>
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    const input = e.currentTarget.elements.namedItem(
                      "cmd",
                    ) as HTMLInputElement;
                    execute(input.value);
                    input.value = "";
                  }}
                >
                  ~/darwin &gt;{" "}
                  <input
                    aria-label="Replay command"
                    name="cmd"
                    autoComplete="off"
                    placeholder="run, policy, ls, help, clear"
                  />
                </form>
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
