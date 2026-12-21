import type { Project } from "../../types/project";
export default function ChangeLog({ project: p }: { project: Project }) {
  if (!p.changeLog.length) return null;
  return (
    <details>
      <summary>
        Approved changes ({p.changeLog.length}) · Revision {p.revision}
      </summary>
      {[...p.changeLog].reverse().map((c) => (
        <div key={c.id}>
          <h3>
            {c.requirementId} ·{" "}
            {p.requirements.find((r) => r.id === c.requirementId)?.title}
          </h3>
          <small>
            Revision {c.revision} · {new Date(c.timestamp).toLocaleString()}
          </small>
          <p>
            {c.previousValue ?? "To be confirmed"} ({c.previousStatus}) →{" "}
            {c.newValue} ({c.newStatus})
          </p>
          {c.evidence.map((e, i) => (
            <blockquote key={i}>
              {e.sourceId} · “{e.quote}”
            </blockquote>
          ))}
        </div>
      ))}
    </details>
  );
}
