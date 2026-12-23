import { afterEach, it, expect, vi } from "vitest";
import type { Project } from "../types/project";
import {
  useProject,
  submit,
  processReply,
  applyReply,
} from "../store/projectStore";
import { analyze } from "../services/api";

const p: Project = {
  projectId: "p",
  projectType: "Design",
  revision: 1,
  sources: [{ id: "S1", type: "request", text: "Logo" }],
  requirements: [
    {
      id: "R1",
      category: "design",
      title: "Logo",
      value: "Logo",
      origin: "request",
      reason: "Explicit",
      reviewStatus: "accepted",
      status: "confirmed",
      suggestedOptions: [],
      evidence: [
        { sourceId: "S1", quote: "Logo", start: 0, end: 4, verified: true },
      ],
    },
  ],
  questions: [],
  changeLog: [],
  pendingUpdates: [],
  warnings: [],
};
const draft = {
  revision: 1,
  brief: "Handwritten",
  checked: [true],
  dirty: true,
  questions: [],
  deliverables: ["Logo"],
};
afterEach(() => {
  vi.unstubAllGlobals();
  useProject.setState(useProject.getInitialState(), true);
});
it.each([
  {},
  { ...p, requirements: [] },
  {
    ...p,
    revision: 2,
    requirements: [{ ...p.requirements[0], value: "Hidden change" }],
  },
])("retains the prior state on a bad review response", async (result) => {
  useProject.setState({ project: p, draft });
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json(result)));
  expect(await submit({ type: "reject", requirementId: "R1" })).toBe(false);
  expect(useProject.getState()).toMatchObject({
    project: p,
    draft,
    error: expect.any(String),
  });
});
it("keeps an approved requirement intact on an unrelated addition", async () => {
  useProject.setState({ project: p, draft });
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(
      Response.json({
        ...p,
        revision: 2,
        requirements: [
          { ...p.requirements[0], value: "Changed" },
          {
            ...p.requirements[0],
            id: "R2",
            title: "Note",
            value: "Review",
            origin: "manual",
            status: "unclear",
            reviewStatus: "edited",
            evidence: [],
          },
        ],
      }),
    ),
  );
  expect(await submit({ type: "add", title: "Note", value: "Review" })).toBe(
    false,
  );
  expect(useProject.getState().project).toBe(p);
});
it("deduplicates submission and ignores late replies after project changes", async () => {
  const fetch = vi
    .fn()
    .mockResolvedValue(
      Response.json({ brief: "Late", questions: [], deliverables: [] }),
    );
  vi.stubGlobal("fetch", fetch);
  useProject.setState({ project: p, draft });
  const first = submit();
  const second = submit();
  useProject.setState({ project: { ...p, revision: 2 } });
  await Promise.all([first, second]);
  expect(fetch).toHaveBeenCalledOnce();
  expect(useProject.getState().draft).toBe(draft);
  expect(useProject.getState().preview).toBeUndefined();
});
it("rejects invalid evidence and duplicate identifiers in an otherwise shaped result", async () => {
  const r = { ...p.requirements[0], reviewStatus: "pending" };
  const fetch = vi.fn();
  vi.stubGlobal("fetch", fetch);
  for (const requirements of [
    [r, r],
    [{ ...r, evidence: [{ ...r.evidence[0], end: 2 }] }],
  ]) {
    fetch.mockResolvedValueOnce(
      Response.json({
        project: { ...p, revision: 0, requirements },
        warnings: [],
      }),
    );
    await expect(analyze("Logo")).rejects.toThrow("Unexpected");
  }
});
it("keeps unsent text and staged decisions during outages", async () => {
  const fetch = vi.fn().mockRejectedValue(new Error("offline"));
  vi.stubGlobal("fetch", fetch);
  useProject.setState({ project: p, draft, replyText: "Changed" });
  await processReply();
  expect(useProject.getState().replyText).toBe("Changed");
  const reply = {
    source: { id: "S2", type: "reply" as const, text: "Changed" },
    proposals: [
      {
        id: "P1",
        questionId: "Q1",
        baseRevision: 1,
        requirementId: "R1",
        previousValue: "Logo",
        proposedValue: "Changed",
        proposedStatus: "confirmed" as const,
        evidence: [
          {
            sourceId: "S2",
            quote: "Changed",
            start: 0,
            end: 7,
            verified: true,
          },
        ],
        reason: "Explicit",
      },
    ],
    warnings: [],
    unmatchedAnswers: [],
  };
  useProject.setState({ reply });
  await Promise.all([applyReply(["P1"]), applyReply(["P1"])]);
  expect(fetch).toHaveBeenCalledTimes(2);
  expect(useProject.getState()).toMatchObject({
    project: p,
    draft,
    reply,
    replyText: "Changed",
  });
});
