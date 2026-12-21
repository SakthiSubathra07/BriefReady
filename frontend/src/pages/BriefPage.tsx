import ReplyInput from "../components/reply/ReplyInput";
import ChangeLog from "../components/reply/ChangeLog";
import { type Draft, useProject } from "../store/projectStore";
import BriefEditor from "../components/brief/BriefEditor";
import ClientQuestions, { numbered } from "../components/brief/ClientQuestions";
import DeliverablesChecklist, {
  checklist,
} from "../components/brief/DeliverablesChecklist";
import CopyButton from "../components/brief/CopyButton";

function full(d: Draft) {
  return [
    d.brief,
    "## Deliverables checklist\n" + checklist(d),
    "## Prioritized clarification questions\n" + numbered(d),
  ].join("\n\n");
}
export default function BriefPage({ draft }: { draft: Draft }) {
  const { preview, project } = useProject();
  return (
    <div className="draft">
      {project && <ChangeLog project={project} />}
      {preview ? (
        <>
          <h2>Review changes before replacing</h2>
          <p>
            Replacing the draft also replaces edited questions and checklist
            progress.
          </p>
          <div className="actions">
            <button onClick={() => useProject.setState({ preview: undefined })}>
              Keep my draft
            </button>
            <button
              className="primary"
              onClick={() =>
                useProject.setState({ draft: preview, preview: undefined })
              }
            >
              Replace draft
            </button>
          </div>
          <div className="comparison">
            <div>
              <h3>Current draft</h3>
              <pre>{full(draft)}</pre>
            </div>
            <div>
              <h3>New draft</h3>
              <pre>{full(preview)}</pre>
            </div>
          </div>
        </>
      ) : (
        <>
          <div className="row">
            <h2>Project brief</h2>
            <CopyButton label="Copy full brief" text={full(draft)} />
          </div>
          {draft.revision !== project?.revision && (
            <p role="status">
              Review has changed. Regenerate to compare with this saved draft.
            </p>
          )}
          <p>
            {draft.dirty ? "Edited draft. " : ""}Draft edits do not change the
            reviewed requirements.
          </p>
          <ReplyInput />
          <div className="columns">
            <BriefEditor brief={draft.brief} />
            <div>
              <DeliverablesChecklist draft={draft} />
              <ClientQuestions draft={draft} />
            </div>
          </div>
        </>
      )}
    </div>
  );
}
