import { useProject } from "../store/projectStore";
import { useState } from "react";
import type { Project, Requirement } from "../types/project";
import OriginalRequest from "../components/analysis/OriginalRequest";
import RequirementCard from "../components/analysis/RequirementCard";
const filters = [
  "all",
  "confirmed",
  "unclear",
  "missing",
  "conflicts",
  "rejected",
];
export default function AnalysisPage({ project: p }: { project: Project }) {
  const [filter, setFilter] = useState("all");
  const [id, setId] = useState("");
  const choices = useProject((s) => s.choices) ?? {};
  const active = new Set(
    p.requirements
      .filter(
        (r) =>
          r.reviewStatus !== "rejected" &&
          !(r.status === "confirmed" && r.reviewStatus === "accepted"),
      )
      .map((r) => r.id),
  );
  const questions = p.questions.filter(
    (q) => q.status === "open" && q.requirementIds.some((i) => active.has(i)),
  );
  const group = (key: string) =>
    p.requirements.filter((r) =>
      key === "rejected"
        ? r.reviewStatus === "rejected"
        : r.reviewStatus !== "rejected" &&
          (key === "all" ||
            r.status === key ||
            (key === "conflicts" && r.category === "conflict")),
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
            <summary>Clarification questions ({questions.length})</summary>
            {!questions.length && <p>No open questions.</p>}
            <ol>
              {questions.map((q) => (
                <li key={q.id}>
                  <b>
                    {q.id} · {q.priority} priority
                  </b>{" "}
                  · {q.text}
                </li>
              ))}
            </ol>
          </details>
        </div>
        <div className="cards">
          {!visible.length && (
            <p>
              {p.requirements.length
                ? "No requirements in this view."
                : "No requirements yet. Add a requirement above or reset to try another request."}
            </p>
          )}
          {visible.map((item) => (
            <RequirementCard
              key={item.id}
              item={item}
              active={current === item}
              select={() => select(item)}
              choice={choices[item.id]}
              choose={(v) =>
                useProject.setState({ choices: { ...choices, [item.id]: v } })
              }
            />
          ))}
        </div>
      </div>
    </section>
  );
}
