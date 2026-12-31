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

test("local contract comparison links each seed to actual spans and predictions", () => {
  const report = JSON.parse(readFileSync(new URL("../src/contracts.json", import.meta.url)));
  const run = JSON.parse(gunzipSync(readFileSync(new URL("../../evidence/contracts.json.gz", import.meta.url))));
  assert.equal(run.official, false);
  for (const [name,id,n] of [["inference", report.trace,17],["equals",report.replay,151]]) {
    const saved=JSON.parse(gunzipSync(readFileSync(new URL("../../evidence/"+name+".json.gz",import.meta.url))));
    assert.equal(saved.trace,id);
    assert.equal(saved.spans.length,n);
    assert.ok(saved.spans.every(x=>x.context.trace_id==="0x"+id));
  }
  assert.equal(report.calls,150);
  assert.deepEqual(report.examples,run.rows.filter(x=>x.seed===11));
  for (const part of report.parts) for (const [i,seed] of [11,23,41].entries()) {
    const group=run.rows.filter(x=>x.seed===seed && x.split===part.name);
    assert.equal(group.length,part.count);
    assert.equal(group.filter(x=>x.before===x.expected).length,part.original[i]);
    assert.equal(group.filter(x=>x.after===x.expected).length,part.passed[i]);
    assert.equal(group.filter(x=>x.tool_only).length,part.tool_only[i]);
  }
});
