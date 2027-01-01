const tau = Math.PI * 2;
export const rings = Array.from({ length: 26 }, (_, j) => {
  const radius = 24 + j * 20;
  return {
    radius,
    stage: Math.floor((j % 21) / 3),
    size: 9 + j * 0.35,
    start: ((j * 137 + 20) * Math.PI) / 180,
    speed: (j % 4 === 0 ? -tau : tau) / (65 + j * 4 + (j % 4) * 15),
    segments: Math.max(8, Math.ceil((tau * radius) / 120)),
  };
});

export function stageAt(distance: number) {
  return rings[Math.max(0, Math.round((distance - 24) / 20))]?.stage ?? -1;
}

export function heroFrame(width: number, height: number, progress: number) {
  const p = Math.max(0, Math.min(1, progress));
  const t = Math.min(1, 2.1 * p);
  const split = t * t * (3 - 2 * t);
  const mobile = width <= 760;
  const left = mobile ? 0 : width * 0.5055 * (1 - split);
  const top = mobile ? height * 0.62 * (1 - split) : 0;
  const diameter = mobile ? Math.min(width, height * .45) : Math.min(width * .51, height * .8);
  return {
    left,
    top,
    split,
    mobile,
    x: (width + left) / 2,
    y: height * .5 + top * .35,
    scale: (diameter * (1 + 4 * p * p)) / 1080,
    turn: (p * Math.PI) / 4,
    hole:
      Math.pow(Math.max(0, (p - 0.48) / 0.52), 2) *
      0.84 *
      Math.max(width, height),
  };
}

export function approach(from: number, to: number, elapsed: number) {
  return Math.abs(from - to) < 0.01
    ? to
    : to + (from - to) * Math.exp(-elapsed / 95);
}
