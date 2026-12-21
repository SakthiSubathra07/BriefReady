import { updateDraft, type Draft } from "../../store/projectStore";
import CopyButton from "./CopyButton";
export function numbered(d: Draft) {
  return (
    d.questions
      .map((q, i) => [i + 1, ". [", q.id, "] ", q.text].join(""))
      .join("\n") || "No open questions."
  );
}
export default function ClientQuestions({ draft: d }: { draft: Draft }) {
  return (
    <section>
      <h3>Clarification questions</h3>
      {!d.questions.length && <p>No open questions.</p>}
      {d.questions.map((q, i) => (
        <div key={q.id}>
          <label htmlFor={q.id}>
            {q.id} · {q.priority} priority
          </label>
          <textarea
            id={q.id}
            rows={3}
            value={q.text}
            onChange={(e) =>
              updateDraft({
                questions: d.questions.map((current, j) =>
                  j === i ? { ...current, text: e.target.value } : current,
                ),
              })
            }
          />
        </div>
      ))}
      <CopyButton label="Copy numbered questions" text={numbered(d)} />
    </section>
  );
}
