import type { Source, Evidence } from "../types/project";
export function spans(source: Source, evidence: Evidence[]) {
  const ranges: { start: number; end: number }[] = [];
  for (const e of evidence
    .filter(
      (e) =>
        e.sourceId === source.id &&
        e.verified &&
        e.start >= 0 &&
        e.end > e.start &&
        e.end <= source.text.length &&
        source.text.slice(e.start, e.end) === e.quote,
    )
    .sort((a, b) => a.start - b.start)) {
    const last = ranges.at(-1);
    if (last && e.start < last.end) last.end = Math.max(last.end, e.end);
    else ranges.push({ start: e.start, end: e.end });
  }
  return ranges;
}
