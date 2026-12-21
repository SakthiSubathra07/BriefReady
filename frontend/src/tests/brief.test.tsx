// @vitest-environment jsdom
import { afterEach, it, expect, vi } from "vitest";
import { render, screen, fireEvent, cleanup } from "@testing-library/react";
import CopyButton from "../components/brief/CopyButton";
import ReviewControls from "../components/analysis/ReviewControls";
import { useProject } from "../store/projectStore";
import type { Project } from "../types/project";
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  useProject.setState(useProject.getInitialState(), true);
});
it("provides manual copy when permission is denied", async () => {
  vi.stubGlobal("navigator", {
    clipboard: { writeText: vi.fn().mockRejectedValue(Error()) },
  });
  render(<CopyButton text="keep my text" label="Copy section" />);
  fireEvent.click(screen.getByText("Copy section"));
  expect(await screen.findByDisplayValue("keep my text")).toBeTruthy();
});
it("sends only manual input for an addition", async () => {
  const project = { projectId: "demo", revision: 1 } as Project;
  useProject.setState({ project });
  const mock = vi
    .fn()
    .mockResolvedValue(Response.json({ ...project, revision: 2 }));
  vi.stubGlobal("fetch", mock);
  render(<ReviewControls />);
  fireEvent.click(screen.getByText("Add requirement"));
  fireEvent.change(screen.getByLabelText("Title"), {
    target: { value: "Logo" },
  });
  fireEvent.change(screen.getByLabelText("Freelancer note"), {
    target: { value: "New artwork" },
  });
  fireEvent.click(screen.getByText("Save note"));
  await screen.findByText("Add requirement");
  expect(JSON.parse(mock.mock.calls[0][1].body).reviewActions).toEqual([
    { type: "add", title: "Logo", value: "New artwork" },
  ]);
  expect(useProject.getState().project?.revision).toBe(2);
});
