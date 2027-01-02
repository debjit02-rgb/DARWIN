import bundled from "./evidence-v1.json" with { type: "json" };

// Keep the answers and twin examples pinned to the same recorded study.
function matches(value: unknown, expected: unknown): boolean {
  if (expected === value) return true;
  if (!expected || !value || typeof expected !== "object" || typeof value !== "object"
      || Array.isArray(expected) !== Array.isArray(value)) return false;
  return Object.keys(value).length === Object.keys(expected).length &&
    Object.entries(expected).every(([key, item]) => Object.hasOwn(value,key) &&
      matches((value as Record<string,unknown>)[key], item));
}

export async function loadEvidence(site: DOMStringMap) {
  if (site.evidence === "v1" && site.runtime === "amplify" && site.api &&
      /^https:\/\/[a-z0-9-]+\.vercel\.app$/.test(site.api)) {
    try {
      const response = await fetch(site.api + "/evidence/v1", {
        credentials: "omit", signal: AbortSignal.timeout(5000),
      });
      if (response.ok) {
        const data = await response.json();
        if (data?.version === 1 && data.mode === "recorded" && data.official === false &&
            matches(data, bundled)) return {report: data as typeof bundled, source: "API"};
      }
    } catch { /* Keep the bundled report when offline. */ }
  }
  return {report: bundled, source: "Bundled"};
}
