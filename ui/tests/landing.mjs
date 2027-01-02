import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const study = JSON.parse(
  readFileSync(new URL("../src/study.json", import.meta.url)),
);
const { runs } = JSON.parse(
  readFileSync(new URL("../../DARWIN.html", import.meta.url), "utf8")
    .split('id="recordings">')[1]
    .split("</script>")[0],
);
test("the receipt keeps the regression even when the total improves", () => {
  const base = study.dev.filter((r) => r.before === r.expected);
  const fixed = study.dev.filter((r) => r.before !== r.expected && r.passed);
  const lost = base.filter((r) => !r.passed);
  assert.deepEqual(
    [
      study.dev.length,
      base.length,
      fixed.length,
      lost.length,
      study.dev.filter((r) => r.passed).length,
    ],
    [18, 6, 10, 1, 15],
  );
  assert.equal(lost[0].key, "statistics/quantiles");
  assert.deepEqual(
    study.twins.slice(0, 2).map((r) => r.passed),
    [true, false],
  );
  assert.equal(study.hold.filter((r) => r.passed).length, 3);
});
test("the two gallery links select the recordings shown in their previews", () => {
  assert.deepEqual(
    [runs[0], runs[3]].map((r) => [
      r.task,
      r.budget,
      r.candidates[0].passed,
      r.candidates[r.selected].passed,
      r.reserved.selected,
    ]),
    [
      ["release", 256, 6, 12, 8],
      ["source", 256, 5, 18, 7],
    ],
  );
});
