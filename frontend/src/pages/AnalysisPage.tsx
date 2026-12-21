import { useState } from "react";
import type { Project, Requirement } from "../types/project";
import OriginalRequest from "../components/analysis/OriginalRequest";
import RequirementCard from "../components/analysis/RequirementCard";
const filters = ["all", "confirmed", "unclear", "missing", "conflicts"];
export default function AnalysisPage({ project: p }: { project: Project }) {
  const [filter, setFilter] = useState("all");
  const [id, setId] = useState("");
  const [choices, setChoices] = useState<Record<string, string>>({});
  const group = (key: string) =>
    p.requirements.filter(
      (r) =>
        key === "all" ||
        r.status === key ||
        (key === "conflicts" && r.category === "conflict"),
    );
  const visible = group(filter);
  const current = visible.find((r) => r.id === id) ?? visible[0];
  function select(r: Requirement) {
    setId(r.id);
    if (window.innerWidth <= 760 && r.evidence.some((e) => e.verified))
      document.querySelector("aside")?.scrollIntoView?.({ block: "start" });
  }
  return (
    <section className="analysis" aria-label="Analysis results">
      <h2>{p.projectType}</h2>
      {p.warnings.map((w, i) => (
        <p key={i} role="status">
          {w}
        </p>
      ))}
      <div className="filters">
        {filters.map((f) => (
          <button
            key={f}
            aria-pressed={filter === f}
            onClick={() => {
              setFilter(f);
              setId("");
            }}
          >
            {f} ({group(f).length})
          </button>
        ))}
      </div>
      <div className="workspace">
        <div>
          <OriginalRequest
            key={current?.id}
            sources={p.sources}
            evidence={current?.evidence ?? []}
          />
          <details open>
            <summary>Clarification questions ({p.questions.length})</summary>
            {!p.questions.length && <p>No open questions.</p>}
            <ol>
              {p.questions.map((q) => (
                <li key={q.id}>
                  <b>{q.priority} priority</b> · {q.text}
                </li>
              ))}
            </ol>
          </details>
        </div>
        <div className="cards">
          {!visible.length && <p>No requirements in this view.</p>}
          {visible.map((item) => (
            <RequirementCard
              key={item.id}
              item={item}
              active={current === item}
              select={() => select(item)}
              choice={choices[item.id]}
              choose={(v) => setChoices({ ...choices, [item.id]: v })}
            />
          ))}
        </div>
      </div>
    </section>
  );
}
