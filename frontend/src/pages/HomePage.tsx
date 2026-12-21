import RequestInput from "../components/request/RequestInput";
import { useProject, submit, reset } from "../store/projectStore";
import AnalysisPage from "./AnalysisPage";
import BriefPage from "./BriefPage";
import ReviewControls from "../components/analysis/ReviewControls";
export default function HomePage() {
  const { project, busy, error, draft, showBrief, preview } = useProject();
  return (
    <>
      {!project ? (
        <>
          <div className="intro">
            <div className="eyebrow">Request analyzer</div>
            <h1>What does the client need?</h1>
            <p>
              Check the evidence, spot gaps and clarify conflicting requests.
            </p>
          </div>
          <RequestInput />
        </>
      ) : (
        <>
          <div className="workspaceBar">
            <div className="actions">
              {showBrief ? (
                <button
                  disabled={!!busy || !!preview}
                  onClick={() => useProject.setState({ showBrief: false })}
                >
                  Back to review
                </button>
              ) : (
                <>
                  {draft && (
                    <button
                      onClick={() => useProject.setState({ showBrief: true })}
                    >
                      Open draft
                    </button>
                  )}
                </>
              )}
              <button disabled={!!busy} onClick={reset}>
                Reset project
              </button>
              <button
                className="primary"
                disabled={!!busy || !!preview}
                onClick={() => submit()}
              >
                {draft ? "Regenerate brief" : "Generate brief"}
              </button>
            </div>
            <small>Refreshing clears reviews and draft edits.</small>
            {busy && <p role="status">{busy}</p>}
            {error && <p role="alert">{error}</p>}
          </div>
          {showBrief && draft ? (
            <BriefPage draft={draft} />
          ) : (
            <>
              <ReviewControls />
              <AnalysisPage key={project.projectId} project={project} />
            </>
          )}
        </>
      )}
      <footer>Refreshing clears your request and results.</footer>
    </>
  );
}
