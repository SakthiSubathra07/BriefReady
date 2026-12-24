import { useEffect, useRef } from "react";

const STEP = 8; // width of one snow column in px
const MAX = 70; // deepest the drift can get

/** Falling snow that settles along the bottom. Brush it with the pointer to clear it. */
export default function Snow() {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current;
    const g = c?.getContext("2d");
    if (!c || !g || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let pile: number[] = [];
    let frame = 0;
    let last = performance.now();
    const flakes = Array.from({ length: 160 }, () => ({
      x: Math.random(),
      y: Math.random(),
      z: 0.3 + Math.random() * 0.7,
    }));
    const fit = () => {
      c.width = innerWidth;
      c.height = innerHeight;
      pile = Array.from({ length: Math.ceil(innerWidth / STEP) + 1 }, (_, i) => pile[i] ?? 0);
    };
    const brush = (e: PointerEvent) => {
      pile = pile.map((h, i) => {
        const d = Math.abs(i * STEP - e.clientX);
        const floor = c.height - e.clientY;
        return d < 60 && floor < h + 40 ? Math.max(0, h - (60 - d) * 0.5) : h;
      });
    };
    const draw = (now: number) => {
      const dt = Math.min(0.05, (now - last) / 1000); // same speed on any screen
      last = now;
      const day = document.documentElement.dataset.theme === "day";
      g.clearRect(0, 0, c.width, c.height);
      g.fillStyle = day ? "#6cc4ec" : "#d9f6ff";
      for (const f of flakes) {
        f.y += (dt * (25 + f.z * 55)) / c.height;
        f.x += (Math.sin(now / 1400 + f.z * 20) * dt * 12) / c.width;
        const col = Math.round((f.x * c.width) / STEP);
        if (f.y * c.height >= c.height - (pile[col] ?? 0)) {
          for (let k = -3; k <= 3; k++)
            if (pile[col + k] !== undefined)
              pile[col + k] = Math.min(MAX, pile[col + k] + (4 - Math.abs(k)) * 0.5);
          f.y = -0.02;
          f.x = Math.random();
        }
        g.globalAlpha = 0.35 + f.z * 0.6;
        g.beginPath();
        g.arc(f.x * c.width, f.y * c.height, 1 + f.z * 2.2, 0, 7);
        g.fill();
      }
      // Level neighbouring columns so the drift stays soft.
      pile = pile.map((h, i) => ((pile[i - 1] ?? h) + h * 6 + (pile[i + 1] ?? h)) / 8);
      g.globalAlpha = 0.92;
      g.shadowColor = "#a5ecff";
      g.shadowBlur = 18;
      g.beginPath();
      g.moveTo(0, c.height);
      pile.forEach((h, i) => g.lineTo(i * STEP, c.height - h));
      g.lineTo(c.width, c.height);
      g.fill();
      g.shadowBlur = 0;
      frame = requestAnimationFrame(draw);
    };
    fit();
    addEventListener("resize", fit);
    addEventListener("pointermove", brush);
    frame = requestAnimationFrame(draw);
    return () => {
      cancelAnimationFrame(frame);
      removeEventListener("resize", fit);
      removeEventListener("pointermove", brush);
    };
  }, []);
  return <canvas ref={ref} className="snow" aria-hidden="true" />;
}
