import { useEffect, useRef } from "react";

/** Night-mode galaxy. Stars orbit slowly and follow the pointer, nearer ones further. */
export default function Stars() {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current;
    const g = c?.getContext("2d");
    if (!c || !g) return;
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const stars = Array.from({ length: 800 }, (_, i) => ({
      r: Math.random() ** 0.6,
      a: (i % 3) * 2.094 + Math.random() * 1.4,
      z: 0.2 + Math.random() * 0.8,
    }));
    let mx = 0, my = 0, x = 0, y = 0, frame = 0;
    const move = (e: PointerEvent) => {
      mx = e.clientX - innerWidth / 2;
      my = e.clientY - innerHeight / 2;
    };
    const draw = (t: number) => {
      if (c.width !== innerWidth || c.height !== innerHeight) {
        c.width = innerWidth;
        c.height = innerHeight;
      }
      x += (mx - x) * 0.06;
      y += (my - y) * 0.06;
      g.clearRect(0, 0, c.width, c.height);
      const R = Math.hypot(c.width, c.height) / 2;
      for (const s of stars) {
        const a = s.a + s.r * 3 + (still ? 0 : t * 0.00003);
        g.globalAlpha = 0.25 + s.z * 0.7;
        const day = document.documentElement.dataset.theme === "day";
        g.fillStyle = day ? "#3aa6d8" : s.z > 0.7 ? "#a5ecff" : "#ffffff";
        g.beginPath();
        g.arc(
          c.width / 2 + Math.cos(a) * s.r * R + x * s.z * 0.35,
          c.height / 2 + Math.sin(a) * s.r * R * 0.6 + y * s.z * 0.35,
          s.z * 2,
          0,
          7,
        );
        g.shadowColor = "#a5ecff";
        g.shadowBlur = s.z > 0.85 ? 12 : 0;
        g.fill();
      }
      frame = requestAnimationFrame(draw);
    };
    if (!still) addEventListener("pointermove", move);
    frame = requestAnimationFrame(draw);
    return () => {
      cancelAnimationFrame(frame);
      removeEventListener("pointermove", move);
    };
  }, []);
  return <canvas ref={ref} className="stars" aria-hidden="true" />;
}
