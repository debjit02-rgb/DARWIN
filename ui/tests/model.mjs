import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  lineage,
  findLosses,
  sameFlags,
  dev,
  status,
  api,
} from "../src/model.ts";
const html = readFileSync(
  new URL("../../DARWIN.html", import.meta.url),
  "utf8",
);
const { runs, demo } = JSON.parse(
  html.split('id="recordings">')[1].split("</script>")[0],
);
for (const r of runs) {
  test(r.task + " / " + r.budget, () => {
    for (const c of r.candidates) {
      const path = lineage(r, c);
      assert.equal(path.length, c.flags.length + 1);
      assert.equal(path[0].id, 0);
      assert.equal(path.at(-1), c);
      assert.equal(c.answers.length, dev(r).length);
      assert.equal(r.candidates.filter((a) => sameFlags(a, c.flags)).length, 1);
    }
    for (const { c, e, i } of findLosses(r)) {
      assert.equal(e.before, e.expected);
      assert.notEqual(c.answers[i], e.expected);
      if (e.critical) assert.equal(status(r, c), "Critical");
    }
    assert.ok(sameFlags(r.candidates[r.selected], r.policy.flags));
  });
}
test("paired replay reproduces each score", () => {
  for (const [key, row] of Object.entries(demo.results)) {
    assert.equal(
      demo.cases.filter((c) => demo.answers[key][c.name] === c.expected).length,
      row.passed,
    );
  }
  assert.equal(demo.results.drops_veto.passed, demo.results.baseline.passed);
  assert.equal(demo.results.drops_veto.eligible, false);
});
test("reject incomplete and unavailable runs", async (t) => {
  const mock = t.mock.method(globalThis, "fetch", async () =>
    Response.json({ task: "release", budget: 64 }),
  );
  await assert.rejects(api("release", 64, false), /Incomplete/);
  mock.mock.mockImplementation(async () =>
    Response.json({ error: "Unavailable" }, { status: 503 }),
  );
  await assert.rejects(api("release", 64, true), /Unavailable/);
});
