import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
const data = JSON.parse(
  readFileSync(new URL("../src/study.json", import.meta.url)),
);
const raw = JSON.parse(
  gunzipSync(
    readFileSync(new URL("../../evidence/paired.json.gz", import.meta.url)),
  ),
);
test("every displayed score comes from the recorded comparison", () => {
  assert.deepEqual(data.table, raw.table);
  assert.equal(data.total, raw.requests.length);
  assert.equal(data.unique, Object.keys(raw.evidence).length);
  assert.equal(data.trace, raw.trace);
  assert.equal(data.table.length, 6);
});
test("the signed-off display includes every miss and the rejection", () => {
  const s = raw.study.find((x) => x.arm === "darwin" && x.seed === data.seed);
  assert.deepEqual(s.blocked, data.blocked);
  for (const [view, key] of [
    ["dev", "chosen"],
    ["hold", "after"],
    ["twins", "stress"],
  ]) {
    const evidence = (key === "stress" ? s.stress.at(-1) : s[key]).map(
      (id) => raw.evidence[id],
    );
    assert.equal(evidence.length, data[view].length);
    data[view].forEach((r, i) => {
      assert.equal(r.after, evidence[i].actual);
      assert.equal(r.passed, r.after === r.expected);
      assert.equal(r.question, evidence[i].question);
    });
  }
});
