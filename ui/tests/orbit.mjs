import { test } from "node:test";
import assert from "node:assert/strict";
import { heroFrame, stageAt, approach, rings } from "../src/orbitMotion.ts";
import { getAtlas, paint } from "../src/ringAtlas.ts";

test("hero expands continuously from the split layout and covers every corner", () => {
  for (const [w, h] of [
    [390, 844],
    [760, 800],
    [761, 700],
    [920, 670],
    [1440, 900],
    [1920, 1080],
  ]) {
    let prev = heroFrame(w, h, 0);
    assert.equal(prev.top, w <= 760 ? h * 0.62 : 0);
    assert.equal(prev.left, w <= 760 ? 0 : w * 0.5055);
    assert.deepEqual(heroFrame(w, h, -0.4), prev);
    const radius = 510 * prev.scale;
    assert.ok(prev.x + radius <= w && prev.y + radius <= h);
    for (let i = 1; i <= 100; i++) {
      const next = heroFrame(w, h, i / 100);
      assert.ok(
        next.split >= prev.split &&
          next.scale >= prev.scale &&
          next.hole >= prev.hole,
      );
      assert.ok(
        Math.abs(next.x - prev.x) < w * 0.03 &&
          Math.abs(next.y - prev.y) < h * 0.05,
      );
      prev = next;
    }
    assert.equal(prev.x, w / 2);
    assert.equal(prev.y, h / 2);
    assert.ok(prev.hole >= Math.hypot(w, h) / 2);
    assert.deepEqual(heroFrame(w, h, 1.4), prev);
  }
});

test("all 26 ring hit targets map to the seven stages at any zoom", () => {
  assert.equal(rings.length, 26);
  for (const [i, ring] of rings.entries()) {
    const { scale } = heroFrame(1280, 720, i / 26);
    assert.equal(stageAt((ring.radius * scale) / scale), Math.floor(i / 3) % 7);
  }
  assert.equal(stageAt(555), -1);
});

test("pointer easing is independent of frame rate", () => {
  function simulate(fps) {
    let x = 0;
    for (let i = 0; i < fps / 2; i++) x = approach(x, 9, 1000 / fps);
    return x;
  }
  assert.ok(Math.abs(simulate(60) - simulate(120)) < 1e-8);
  assert.ok(simulate(60) > 8 && simulate(60) < 9);
});

test("cached lettering is shared and redraws skip offscreen tiles", async (t) => {
  let glyphs = 0,
    blits = 0;
  function surface() {
    const canvas = { width: 1440, height: 900, getContext: () => ctx };
    const ctx = {
      canvas,
      setTransform() {},
      resetTransform() {},
      fillRect() {},
      fillText() {
        glyphs++;
      },
      drawImage() {
        blits++;
      },
      beginPath() {},
      arc() {},
      fill() {},
    };
    return canvas;
  }
  globalThis.document = {
    createElement: surface,
    fonts: { load: async () => [] },
  };
  t.after(() => {
    delete globalThis.document;
  });
  const stages = Array.from({ length: 7 }, () => ["Mutation", "", "DARWIN"]);
  const atlas = await getAtlas(stages);
  const before = glyphs;
  assert.ok(before > 1000);
  assert.equal(atlas, await getAtlas(stages));
  const ctx = surface().getContext();
  const angles = rings.map((r) => r.start);
  for (const progress of [0, 0.2, 0.5, 0.8, 1]) {
    const { x, y, scale, turn, left, top, hole } = heroFrame(
      1440,
      900,
      progress,
    );
    blits = 0;
    paint(ctx, atlas, angles, 2, x, y, scale, turn, left, top, hole);
    if (progress === 0) assert.equal(blits, atlas.arcs.flat().length);
    if (progress === 0.5)
      assert.ok(blits > 0 && blits < atlas.arcs.flat().length);
  }
  assert.equal(glyphs, before);
});
