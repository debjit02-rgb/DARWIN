import { useEffect, useRef } from "react";

// Draw once, including the glow. Only the composited layer moves on entry.
function draw(canvas: HTMLCanvasElement) {
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const c = ctx;
  const scale = canvas.width / 900;
  c.scale(scale, scale);
  let seed = 97;
  const rand = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const noise = () => rand() + rand() + rand() - 1.5;
  c.translate(474, 313);
  c.rotate(-.55);
  c.globalCompositeOperation = "lighter";
  function dot(x: number,y: number,r: number,opacity: number,color: string) {
    c.globalAlpha = opacity;
    c.fillStyle = color;
    c.beginPath(); c.arc(x,y,r,0,2*Math.PI); c.fill();
  }
  const ice = "#91fff0", sea = "#13dfbf", blue = "#388dff";
  for (let i=0;i<2300;i++) dot(rand()*1200-600,rand()*1000-500,rand()*1.1,.04+.42*rand(),ice);
  function strand(x:number, a:number, radius=142) {
    const t = x/103 + a + .17*Math.sin(x/132);
    const y = radius*Math.cos(t), z = Math.sin(t);
    return {x:x+z*24, y:y+Math.sin(x/192)*24, z};
  }
  for (let x=-530;x<570;x+=13) {
    const a = strand(x,0), b = strand(x,Math.PI);
    for(let j=0;j<=70;j++) {
      const f = j/70;
      dot(a.x+f*(b.x-a.x),a.y+f*(b.y-a.y),1.18,.18+.32*Math.abs(2*f-1),f<.5?sea:blue);
    }
  }
  for(const side of [0,Math.PI]) {
    for(let j=-16;j<=16;j++) {
      const angle = side + j*.013;
      c.beginPath();
      for(let x=-580;x<580;x+=3) {
        const p = strand(x,angle,142+j*.5);
        c.lineTo(p.x,p.y);
      }
      c.globalAlpha = .055;
      c.lineWidth = .7;
      c.strokeStyle = side?blue:sea;
      c.stroke();
    }
    for(let i=0; i<16500; i++) {
      const x = rand()*1150-575;
      const scatter = i<12500 ? 1 : 4;
      const p = strand(x,side+noise()*.36*scatter,142+noise()*22*scatter);
      const depth = .62+.38*p.z;
      const r = (.35+rand()**3*1.55) * (.85+depth*.4);
      const hue = side ? (rand()<.8 ? blue : ice) : (rand()<.55 ? sea : ice);
      dot(p.x,p.y,r,(.24+rand()*.69)*depth/(scatter**.47),hue);
      if(i%41===0) {
        dot(p.x,p.y,3.4,.65*depth,hue);
        dot(p.x,p.y,8,.09*depth,hue);
      }
    }
  }
  c.resetTransform();
  c.globalAlpha = .48;
  c.filter = "blur(12px)";
  c.drawImage(canvas,0,0);
}

export function Helix() {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const canvas = ref.current;
    if (canvas) draw(canvas);
  }, []);
  return <canvas className="helix" width="1620" height="1116" ref={ref} aria-hidden="true" />;
}
