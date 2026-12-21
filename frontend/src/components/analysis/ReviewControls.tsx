import { useState } from "react";
import { submit, useProject } from "../../store/projectStore";
import type { Requirement } from "../../types/project";
export default function ReviewControls({ item }: { item?: Requirement }) {
  const [editing, setEditing] = useState(false);
  const busy = useProject((s) => s.busy);
  if (editing)
    return (
      <form
        className="reviewForm"
        onSubmit={async (e) => {
          e.preventDefault();
          const fields = new FormData(e.currentTarget);
          const title = String(fields.get("title")).trim(),
            value = String(fields.get("value")).trim();
          if (
            await submit(
              item
                ? { type: "edit", requirementId: item.id, title, value }
                : { type: "add", title, value },
            )
          )
            setEditing(false);
        }}
      >
        <label>
          Title
          <input
            name="title"
            required
            pattern=".*\S.*"
            maxLength={500}
            defaultValue={item?.title}
          />
        </label>
        <label>
          Freelancer note
          <textarea
            required
            name="value"
            maxLength={500}
            defaultValue={item?.value ?? ""}
          />
        </label>
        <p>Changes stay separate from client-confirmed facts.</p>
        <div className="actions">
          <button disabled={!!busy}>Save note</button>
          <button
            type="button"
            disabled={!!busy}
            onClick={() => setEditing(false)}
          >
            Cancel
          </button>
        </div>
      </form>
    );
  if (!item)
    return (
      <button disabled={!!busy} onClick={() => setEditing(true)}>
        Add requirement
      </button>
    );
  const requirementId = item.id;
  return (
    <div className="actions" role="group" aria-label={"Review " + item.title}>
      <small>
        {item.origin === "manual" ? "Freelancer · " : ""}
        {item.reviewStatus}
      </small>
      {item.reviewStatus === "rejected" ? (
        <button
          disabled={!!busy}
          onClick={() => submit({ type: "undo", requirementId })}
        >
          Undo rejection
        </button>
      ) : (
        <>
          <button
            disabled={!!busy || item.reviewStatus === "accepted"}
            onClick={() => submit({ type: "accept", requirementId })}
          >
            Accept
          </button>
          <button disabled={!!busy} onClick={() => setEditing(true)}>
            Edit
          </button>
          <button
            disabled={!!busy}
            className="red"
            onClick={() => submit({ type: "reject", requirementId })}
          >
            Reject
          </button>
        </>
      )}
    </div>
  );
}
