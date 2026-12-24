import { useState, useEffect, useRef } from "react";
import { ArrowRight, ChevronsRight } from "lucide-react";
export default function Opening({ next }: { next: () => void }) {
  const [done, finish] = useState(
    () => matchMedia("(prefers-reduced-motion: reduce)").matches,
  );
  const clip = useRef<HTMLVideoElement>(null);
  useEffect(() => {
    const media = matchMedia("(prefers-reduced-motion: reduce)");
    const stop = () => finish(true);
    media.addEventListener("change", stop);
    clip.current?.play().catch(stop);
    return () => media.removeEventListener("change", stop);
  }, []);
  return (
    <main className="opening">
      {!done && (
        <a
          className="skip"
          href="#create"
          onClick={(e) => {
            e.preventDefault();
            finish(true);
          }}
        >
          Skip <ChevronsRight />
        </a>
      )}
      <div className="cinema">
        {done ? (
          <img
            src="/panther-studio.png"
            alt="BriefReady — Turn information into understanding."
          />
        ) : (
          <video
            ref={clip}
            preload="auto"
            autoPlay
            muted
            playsInline
            onEnded={() => finish(true)}
            onError={() => finish(true)}
            src="/panther-studio.mp4"
            aria-label="BriefReady introduction"
          />
        )}
      </div>
      <div className="cta">
        {done && (
          <button id="create" className="primary" onClick={next}>
            Create Project Brief <ArrowRight />
          </button>
        )}
      </div>
    </main>
  );
}
