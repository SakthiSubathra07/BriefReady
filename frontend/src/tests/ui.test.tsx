// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import App from "../App";
import { useProject } from "../store/projectStore";
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  useProject.setState(useProject.getInitialState(), true);
});
async function setup() {
  const fetchMock = vi
    .fn()
    .mockResolvedValueOnce(Response.json({ mode: "live", status: "ok" }));
  vi.stubGlobal("fetch", fetchMock);
  render(<App />);
  await screen.findByText("Local model");
  fireEvent.change(screen.getByLabelText("Client request"), {
    target: { value: "Need a logo" },
  });
  return fetchMock;
}
it("submits once and shows progress, result and escaped quote", async () => {
  const mock = await setup();
  let finish!: (r: Response) => void;
  mock.mockReturnValueOnce(
    new Promise<Response>((resolve) => {
      finish = resolve;
    }),
  );
  const button = screen.getByText("Analyze request");
  fireEvent.click(button);
  fireEvent.click(button);
  expect(screen.getByRole("status").textContent).toContain("Extracting");
  expect(mock).toHaveBeenCalledTimes(2);
  expect(JSON.parse(mock.mock.calls[1][1].body)).toEqual({
    client_request: "Need a logo",
  });
  finish(
    Response.json({
      warnings: [],
      project: {
        projectId: "test",
        revision: 0,
        changeLog: [],
        pendingUpdates: [],
        projectType: "Design",
        warnings: [],
        sources: [{ id: "S1", type: "request", text: "Need a logo" }],
        questions: [],
        requirements: [
          {
            id: "R01",
            title: "Logo",
            reason: "Explicit",
            status: "unclear",
            reviewStatus: "pending",
            category: "design",
            value: "logo",
            origin: "request",
            suggestedOptions: [],
            evidence: [
              {
                sourceId: "S1",
                start: -1,
                end: -1,
                verified: false,
                quote: "<b>logo</b>",
              },
            ],
          },
        ],
      },
    }),
  );
  await screen.findByText("Logo");
  expect(screen.getByText("“<b>logo</b>”")).toBeTruthy();
});
it("keeps the request after a timeout", async () => {
  const mock = await setup();
  mock.mockResolvedValueOnce(
    Response.json({ message: "Try again" }, { status: 504 }),
  );
  fireEvent.click(screen.getByText("Analyze request"));
  expect((await screen.findByRole("alert")).textContent).toContain("Try again");
  expect(screen.getByDisplayValue("Need a logo")).toBeTruthy();
});
