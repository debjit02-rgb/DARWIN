export type Candidate = {
  id: number;
  parent: number | null;
  flags: string[];
  passed: number;
  families: string[];
  wins: string[];
  losses: string[];
  blockers: string[];
  eligible: boolean;
  answers: string[];
  predict_ms: number;
};
export type Task = "release" | "source";
export type Evidence = {
  name: string;
  expected: string;
  before: string;
  after: string;
  family: string;
  critical: boolean;
  reserved: boolean;
  inputs: null | { approvals: string[]; author: string; green: boolean };
};
export type Run = {
  task: Task;
  started: string;
  elapsed_ms: number;
  python: string;
  genes: string[];
  scorer: string;
  budget: number;
  calls: number;
  size: number;
  candidates: Candidate[];
  selected: number;
  evidence: Evidence[];
  reserved: {
    baseline: number;
    selected: number;
    size: number;
    losses: string[];
    wins: string[];
  };
  policy: { task: Task; flags: string[] };
  rollback: Record<string, number | null>;
  suite_hash: string;
};
export type Demo = {
  cases: {
    name: string;
    approvals: string[];
    green: boolean;
    expected: boolean;
    family: string;
    critical: boolean;
  }[];
  answers: Record<string, Record<string, boolean>>;
  selected: string;
  results: Record<
    string,
    {
      passed: number;
      total: number;
      eligible: boolean;
      critical_losses: string[];
      full_families: string[];
      wins: string[];
      losses: string[];
    }
  >;
};
export const tasks = {
  release: "Synthetic approvals",
  source: "Python signatures",
};
export const descriptions: Record<string, string> = {
  distinct: "Count each approving identity once.",
  canonical: "Trim whitespace and ignore case in names.",
  exclude_author: "Remove approvals from the change author.",
  ignore_checks: "Allow release when a required check fails.",
  defaults: "Omit positional arguments with defaults.",
  bound: "Remove the receiver from bound methods.",
  keyword_only: "Include required keyword-only arguments.",
};
export const pad = (x: number) => String(x).padStart(2, "0");
export const id = (x: number) => "V" + pad(x);
export const title = (s: string) =>
  s.replaceAll("_", " ").replace(/\b\w/g, (c) => c.toUpperCase());
export const delta = (n: number) => (n > 0 ? "+" + n : String(n));
export function lineage(r: Run, c: Candidate) {
  const a = [c];
  while (c.parent !== null) {
    c = r.candidates[c.parent];
    a.unshift(c);
  }
  return a;
}
export const dev = (r: Run) => r.evidence.filter((e) => !e.reserved);
export const mutant = (r: Run, c: Candidate) =>
  c.flags.find((f) => !r.candidates[c.parent ?? 0].flags.includes(f)) ??
  "baseline";
export const status = (r: Run, c: Candidate) =>
  c.id === r.selected
    ? c.id
      ? "Selected"
      : "Retained"
    : c.blockers.length
      ? "Critical"
      : c.eligible
        ? "Eligible"
        : "Declined";
export function reason(r: Run, c: Candidate) {
  if (c.blockers.length)
    return "Rejected. A previously correct critical case failed.";
  if (!c.eligible)
    return "Rejected. Fewer development cases passed than at baseline.";
  if (c.id === r.selected)
    return c.id
      ? "Selected by development rank before the reserved comparison."
      : "No eligible improvement outranked the baseline.";
  return "Eligible. Another policy ranked higher on development results or tie-breaks.";
}
export function sameFlags(c: Candidate, flags: string[]) {
  return (
    c.flags.length === flags.length && c.flags.every((f) => flags.includes(f))
  );
}
export const findLosses = (r: Run) =>
  r.candidates.flatMap((c) =>
    dev(r).flatMap((e, i) => (c.losses.includes(e.name) ? [{ c, e, i }] : [])),
  );
export const api = async (
  task: Task,
  limit: number,
  use_fi: boolean,
): Promise<Run> => {
  const site = typeof document === "undefined" ? undefined : document.documentElement.dataset;
  const origin = site?.runtime === "amplify" ? site.api : "";
  if (origin === undefined || (site?.runtime === "amplify" &&
      !/^https:\/\/[a-z0-9-]+\.vercel\.app$/.test(origin)))
    throw Error("Public API unavailable. Recorded runs remain available.");
  const response = await fetch(origin + "/run", {
    credentials: "omit",
    redirect: "error",
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ task, limit, use_fi }),
    signal: AbortSignal.timeout(100000),
  });
  const result = await response.json();
  if (!response.ok) throw Error(result.error || "Evaluation failed.");
  if (
    result.task !== task ||
    result.budget !== limit ||
    !result.candidates?.[result.selected]?.eligible ||
    !result.candidates.every(
      (c: Candidate) => c.answers?.length === result.size,
    )
  )
    throw Error("Incomplete response. Try again or open a recording.");
  return result;
};
export function download(value: unknown, name: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(value, null, 2)], { type: "application/json" }),
  );
  a.download = "darwin-" + name.replace(/^darwin-/, "").replace(/\.json$/, "") + ".json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}
