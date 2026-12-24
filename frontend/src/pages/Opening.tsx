import { useState, useEffect } from "react";
import PaperGalaxy from "./PaperGalaxy";
import Logo from "../components/layout/Logo";
import { ArrowRight, ChevronsRight } from "lucide-react";
export default function Opening({ next }: { next: () => void }) {
  const [done, finish] = useState(
    () => matchMedia("(prefers-reduced-motion: reduce)").matches,
  );
  useEffect(() => {
    const media = matchMedia("(prefers-reduced-motion: reduce)");
    const stop = () => finish(true);
    media.addEventListener("change", stop);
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
          <div className="glowLogo">
            <Logo />
          </div>
        ) : (
          <PaperGalaxy onEnd={() => finish(true)} />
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
