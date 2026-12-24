import { useEffect, useRef } from "react";

const ease = (t: number) => {
  const x = Math.min(1, Math.max(0, t));
  return x * x * (3 - 2 * x);
};

/** Papers fly in, swirl into a galaxy, then collect in the centre. */
export default function PaperGalaxy({ onEnd }: { onEnd: () => void }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const end = useRef(onEnd);
  end.current = onEnd;
  useEffect(() => {
    const c = ref.current;
    const g = c?.getContext("2d");
    const timer = window.setTimeout(() => end.current(), 5000);
    let frame = 0;
    const papers = Array.from({ length: 380 }, (_, i) => ({
      r: 0.08 + Math.random() ** 0.7 * 0.92,
      a: (i % 3) * 2.094 + Math.random() * 0.9,
      x: (Math.random() - 0.5) * 2.6,
      y: (Math.random() - 0.5) * 2.6,
      s: 5 + Math.random() * 12,
    }));
    const start = performance.now();
    const draw = (now: number) => {
      if (!c || !g) return;
      const t = (now - start) / 1000;
      const w = (c.width = c.clientWidth);
      const h = (c.height = c.clientHeight);
      const form = ease(t / 1.8);
      const gather = ease((t - 3.4) / 1.4);
      const R = Math.min(w * 0.45, h * 0.85);
      for (const p of papers) {
        const a = p.a + p.r * 4 + t * (0.9 - p.r * 0.5) + gather * 5;
        const x = w / 2 + (p.x * w * (1 - form) + Math.cos(a) * p.r * R * form) * (1 - gather);
        const y = h / 2 + (p.y * h * (1 - form) + Math.sin(a) * p.r * R * 0.45 * form) * (1 - gather);
        const s = p.s * (1 - gather * 0.8);
        g.save();
        g.translate(x, y);
        g.rotate(p.a + t);
        g.globalAlpha = 0.35 + (1 - p.r) * 0.65;
        g.fillStyle = "#f2fbfa";
        g.fillRect(-s / 2, -s * 0.65, s, s * 1.3);
        g.fillStyle = "#4fc3ee";
        for (let l = 0; l < 3; l++) g.fillRect(-s * 0.3, -s * 0.35 + l * s * 0.3, s * 0.6, 1);
        g.restore();
      }
      frame = requestAnimationFrame(draw);
    };
    frame = requestAnimationFrame(draw);
    return () => {
      cancelAnimationFrame(frame);
      window.clearTimeout(timer);
    };
  }, []);
  return <canvas ref={ref} className="papers" role="img" aria-label="BriefReady introduction" />;
}
