import type { Source, Evidence } from "../../types/project";
import { spans } from "../../utils/evidence";
import { Fragment } from "react";
export default function EvidenceHighlight({
  source,
  evidence,
}: {
  source: Source;
  evidence: Evidence[];
}) {
  const ranges = spans(source, evidence);
  return (
    <div className="original">
      {ranges.map(({ start, end }, i) => (
        <Fragment key={start}>
          {source.text.slice(ranges[i - 1]?.end ?? 0, start)}
          <mark>{source.text.slice(start, end)}</mark>
        </Fragment>
      ))}
      {source.text.slice(ranges.at(-1)?.end ?? 0)}
    </div>
  );
}
