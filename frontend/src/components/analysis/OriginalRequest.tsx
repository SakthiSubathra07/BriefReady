import type { Source, Evidence } from "../../types/project";
import EvidenceHighlight from "./EvidenceHighlight";
import { useState, useEffect, useRef } from "react";
export default function OriginalRequest({
  sources,
  evidence,
}: {
  sources: Source[];
  evidence: Evidence[];
}) {
  const [id, setId] = useState(
    evidence.find((e) => e.verified)?.sourceId ?? sources[0].id,
  );
  const source = sources.find((s) => s.id === id) ?? sources[0];
  const panel = useRef<HTMLElement>(null);
  useEffect(() => {
    const box = panel.current?.querySelector<HTMLElement>(".original");
    const mark = box?.querySelector("mark");
    if (box && mark) box.scrollTop = mark.offsetTop - box.clientHeight / 3;
  }, [id, evidence]);
  return (
    <aside ref={panel}>
      <h3>Original request</h3>
      {sources.length > 1 && (
        <select
          aria-label="Source"
          value={id}
          onChange={(e) => setId(e.target.value)}
        >
          {sources.map((s) => (
            <option key={s.id} value={s.id}>
              {s.type} · {s.id}
            </option>
          ))}
        </select>
      )}
      <EvidenceHighlight source={source} evidence={evidence} />
      <small>
        Verified means the words match. Check the interpretation separately.
      </small>
    </aside>
  );
}
