import { rings } from "./orbitMotion.ts";

// A tight tile around a short arc avoids compositing 26 screen-sized textures.
// Leave space above and below the tangent for the glyphs and the arc's sag.
const width = 148,
  height = 40,
  baseline = 14,
  columns = 12,
  density = typeof window !== "undefined" && window.innerWidth <= 760 ? 1.5 : 2;
const tau = Math.PI * 2;
const tiles = rings.reduce((count, ring) => count + ring.segments, 0);
function sheet() {
  const canvas = document.createElement("canvas");
  canvas.width = columns * width * density;
  canvas.height = Math.ceil(tiles / columns) * height * density;
  return canvas;
}

function build(stages: string[][]) {
  const normal = sheet();
  const ctx = normal.getContext("2d")!;
  ctx.fillStyle = "#f6f5ef";
  ctx.textAlign = "center";
  let slot = 0;
  const arcs = rings.map(({ radius, stage, size, segments }, j) => {
    const word =
      (j % 3 === 0 ? stages[stage][2] : stages[stage][0].toUpperCase()) +
      "  ·  DARWIN  /  ";
    const span = tau * (0.685 + 0.255 * Math.sin(j * 8.91));
    const count = Math.floor((span * radius) / (size * 0.61));
    const dots = Math.round((tau * radius) / 8.9);
    ctx.font = size + "px Mono, monospace";
    let letter = 0,
      dot = 0;
    return Array.from({ length: segments }, (_, k) => {
      const sx = (slot % columns) * width * density;
      const sy = Math.floor(slot++ / columns) * height * density;
      const middle = (tau * (k + 0.5)) / segments;
      const end = (tau * (k + 1)) / segments;
      function position(angle: number) {
        const s = Math.sin(angle - middle),
          c = Math.cos(angle - middle);
        ctx.setTransform(
          density * c,
          density * s,
          -density * s,
          density * c,
          sx + density * (width / 2 + radius * s),
          sy + density * (baseline + radius * (1 - c)),
        );
      }
      ctx.globalAlpha = 0.29;
      while (dot < dots && (tau * dot) / dots < end) {
        position((tau * dot++) / dots);
        ctx.fillRect(-0.45, -0.5, 0.9, 1);
      }
      ctx.globalAlpha = 0.74 + 0.24 * Math.sin(j * 0.8);
      while (letter < count && (span * (letter + 0.5)) / count < end) {
        position((span * (letter + 0.5)) / count);
        const char = word[letter++ % word.length];
        if (char !== " ") ctx.fillText(char, 0, size * 0.34);
      }
      return { sx, sy, middle };
    });
  });
  const lit = sheet();
  const tint = lit.getContext("2d")!;
  tint.drawImage(normal, 0, 0);
  tint.globalCompositeOperation = "source-in";
  tint.fillStyle = "#ffa660";
  tint.fillRect(0, 0, lit.width, lit.height);
  return { normal, lit, arcs };
}

let shared: Promise<ReturnType<typeof build>> | undefined;
export function getAtlas(stages: string[][]) {
  return (shared ??= document.fonts
    .load("16px Mono")
    .catch(() => [])
    .then(() => build(stages)));
}

export function paint(
  ctx: CanvasRenderingContext2D,
  atlas: ReturnType<typeof build>,
  angles: number[],
  active: number,
  x: number,
  y: number,
  scale: number,
  turn: number,
  left: number,
  top: number,
  hole: number,
) {
  const w = ctx.canvas.width,
    h = ctx.canvas.height;
  ctx.resetTransform();
  ctx.fillStyle = "#1d1d1d";
  ctx.fillRect(Math.floor(left), Math.floor(top), w, h);
  const margin = 80 * scale;
  for (let j = 0; j < rings.length; j++) {
    const { radius, stage } = rings[j];
    const sheet = stage === active ? atlas.lit : atlas.normal;
    if ((radius + 12) * scale < hole) continue;
    for (const arc of atlas.arcs[j]) {
      const angle = angles[j] + arc.middle + turn;
      const c = Math.cos(angle) * scale,
        s = Math.sin(angle) * scale;
      const tx = x + s * radius,
        ty = y - c * radius;
      if (
        tx < left - margin ||
        tx > w + margin ||
        ty < top - margin ||
        ty > h + margin
      )
        continue;
      ctx.setTransform(c, s, -s, c, tx, ty);
      ctx.drawImage(
        sheet,
        arc.sx,
        arc.sy,
        width * density,
        height * density,
        -width / 2,
        -baseline,
        width,
        height,
      );
    }
  }
  ctx.resetTransform();
  ctx.fillStyle = "#ff803d";
  ctx.beginPath();
  ctx.arc(x, y, 6 * scale, 0, tau);
  ctx.fill();
}

// Pre-render each stage once. Rotation and inspection only composite seven layers.
export function genome() {
  return Array.from({length: 7}, (_, stage) => {
    const layer = document.createElement("canvas");
    layer.width = layer.height = window.innerWidth <= 760 ? 768 : 1280;
    const ctx = layer.getContext("2d")!;
    ctx.scale(layer.width, layer.height);
    ctx.translate(.5, .5);
    for (let i = 0; i < 32; i++) {
      const t = (stage + i / 32) / 7;
      ctx.beginPath();
      for (let k = 0; k <= 480; k++) {
        const a = tau * k / 480;
        const r = .166 + .211*t + .071*Math.cos(3*a + t*5)
          + .038*Math.sin(5*a - 7*t) + .019*Math.sin(a + t*11);
        const x = r * Math.cos(a), y = r * Math.sin(a);
        ctx.lineTo(x, y);
        if ((k + i*17) % 37 === 0) {
          ctx.fillStyle = "#ffbd8288";
          ctx.fillRect(x, y, .0016, .0016);
        }
      }
      ctx.lineWidth = .001;
      ctx.strokeStyle = i % 8 === 0 ? "#ffb68199" : "#ff661d60";
      ctx.stroke();
    }
    return layer;
  });
}
