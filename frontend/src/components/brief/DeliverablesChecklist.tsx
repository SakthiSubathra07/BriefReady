import { updateDraft, type Draft } from "../../store/projectStore";
import CopyButton from "./CopyButton";
export function checklist(d: Draft) {
  return (
    d.deliverables
      .map((task, i) => "- [" + (d.checked[i] ? "x" : " ") + "] " + task)
      .join("\n") || "To be confirmed"
  );
}
export default function DeliverablesChecklist({ draft: d }: { draft: Draft }) {
  return (
    <section>
      <h3>Deliverables checklist</h3>
      {!d.deliverables.length && <p>To be confirmed</p>}
      {d.deliverables.map((task, i) => (
        <label key={i}>
          <input
            type="checkbox"
            checked={d.checked[i]}
            onChange={() =>
              updateDraft({
                checked: d.checked.map((v, j) => (i === j ? !v : v)),
              })
            }
          />
          {task}
        </label>
      ))}
      <CopyButton label="Copy checklist" text={checklist(d)} />
    </section>
  );
}
