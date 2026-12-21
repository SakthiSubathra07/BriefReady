import RequestInput from "../components/request/RequestInput";
import { useProject } from "../store/projectStore";
import AnalysisPage from "./AnalysisPage";
export default function HomePage() {
  const project = useProject((s) => s.project);
  return (
    <>
      <div className="intro">
        <div className="eyebrow">Request analyzer</div>
        <h1>What does the client need?</h1>
        <p>Check the evidence, spot gaps and clarify conflicting requests.</p>
      </div>
      <RequestInput />
      {project && <AnalysisPage key={project.projectId} project={project} />}
      <footer>Refreshing clears your request and results.</footer>
    </>
  );
}
