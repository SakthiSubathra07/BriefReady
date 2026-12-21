// @vitest-environment jsdom
import { afterEach, it, expect } from "vitest";
import { render, cleanup, screen, fireEvent } from "@testing-library/react";
import AnalysisPage from "../pages/AnalysisPage";
import OriginalRequest from "../components/analysis/OriginalRequest";
import type { Project, Requirement } from "../types/project";
afterEach(cleanup);
const source = { id: "S1", type: "request" as const, text: "😀 Home modern" };
const base: Requirement = {
  id: "R01",
  title: "Home",
  status: "confirmed",
  category: "page",
  reason: "Explicit",
  reviewStatus: "pending",
  origin: "request",
  value: "Home",
  suggestedOptions: [],
  evidence: [
    { sourceId: "S1", quote: "Home", start: 3, end: 7, verified: true },
  ],
};
const vague: Requirement = {
  ...base,
  id: "R02",
  title: "Style",
  status: "unclear",
  value: "modern",
  suggestedOptions: ["Bold", "Flat", "Simple"],
  evidence: [
    { sourceId: "S1", quote: "modern", start: 8, end: 14, verified: true },
  ],
};
const project: Project = {
  projectId: "p",
  revision: 0,
  projectType: "Website",
  sources: [source],
  requirements: [
    base,
    vague,
    {
      ...base,
      id: "R03",
      title: "Budget",
      status: "missing",
      value: null,
      evidence: [],
    },
  ],
  questions: [],
  pendingUpdates: [],
  changeLog: [],
  warnings: [],
};
it("filters, highlights and preserves tentative choices without changing evidence", () => {
  const { container } = render(<AnalysisPage project={project} />);
  expect(container.querySelector("mark")?.textContent).toBe("Home");
  fireEvent.click(screen.getByText("Style"));
  expect(container.querySelector("mark")?.textContent).toBe("modern");
  expect(container.querySelector(".original")?.textContent).toBe(source.text);
  fireEvent.click(screen.getByText("Bold"));
  expect(screen.getByText("Bold").getAttribute("aria-pressed")).toBe("true");
  fireEvent.click(screen.getByText("missing (1)"));
  expect(screen.queryByText("Style")).toBeNull();
  expect(container.querySelector("mark")).toBeNull();
  fireEvent.click(screen.getByText("unclear (1)"));
  expect(screen.getByText("Bold").getAttribute("aria-pressed")).toBe("true");
  expect(vague.status).toBe("unclear");
  expect(vague.value).toBe("modern");
});
it("uses both verified spans for conflicts and ignores unverified spans", () => {
  const { container } = render(
    <OriginalRequest
      sources={[source]}
      evidence={[
        ...base.evidence,
        ...vague.evidence,
        { ...base.evidence[0], quote: "😀", start: 0, end: 2, verified: false },
      ]}
    />,
  );
  expect(container.querySelectorAll("mark")).toHaveLength(2);
});
