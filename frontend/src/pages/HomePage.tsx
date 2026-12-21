import RequestInput from "../components/request/RequestInput";
import { useProject } from "../store/projectStore";
import { CheckCircle2, CircleHelp } from "lucide-react";
export default function HomePage() {
  const project = useProject((s) => s.project);
  return (
    <>
      <div className="intro">
        <div className="eyebrow">Request analyzer</div>
        <h1>What does the client need?</h1>
        <p>
          Separate clear requirements from vague details, with quotes from the
          request.
        </p>
      </div>
      <RequestInput />
      {project && (
        <section aria-live="polite">
          <h2>{project.projectType}</h2>
          {project.warnings.map((w) => (
            <p key={w}>{w}</p>
          ))}
          {!project.requirements.length && (
            <p>
              No explicit requirements found. Add more detail and try again.
            </p>
          )}
          {project.requirements.map((r) => (
            <article key={r.id}>
              <div className="row">
                <h3>{r.title}</h3>
                <small className={r.status}>
                  {r.status === "confirmed" ? <CheckCircle2 /> : <CircleHelp />}
                  {r.status}
                </small>
              </div>
              <p>{r.reason}</p>
              {r.evidence.map((e, i) => (
                <blockquote key={i}>“{e.quote}”</blockquote>
              ))}
            </article>
          ))}
        </section>
      )}
      <footer>Refreshing clears your request and results.</footer>
    </>
  );
}
