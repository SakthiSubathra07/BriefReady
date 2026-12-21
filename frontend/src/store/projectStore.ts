import { create } from "zustand";
import type { Project, ReviewAction, BriefResult } from "../types/project";
import * as api from "../services/api";
export interface Draft extends BriefResult {
  revision: number;
  checked: boolean[];
  dirty: boolean;
}
export const useProject = create<{
  text: string;
  project?: Project;
  server?: Awaited<ReturnType<typeof api.health>>;
  busy?: string;
  error?: string;
  choices: Record<string, string>;
  draft?: Draft;
  preview?: Draft;
  showBrief?: boolean;
}>(() => ({ text: "", choices: {} }));
const set = useProject.setState;
export function reset() {
  if (
    !useProject.getState().busy &&
    window.confirm(
      "Clear this request, all reviews and any draft? This cannot be undone.",
    )
  )
    set({
      text: "",
      project: undefined,
      draft: undefined,
      preview: undefined,
      choices: {},
      error: undefined,
      showBrief: false,
    });
}
export async function submit(action?: ReviewAction) {
  const { project, busy, draft } = useProject.getState();
  if (!project || busy) return false;
  set({
    busy: action ? "Saving review…" : "Building draft…",
    error: undefined,
  });
  try {
    if (action) {
      const updated = await api.review(project, action);
      const choices = { ...useProject.getState().choices };
      if (action.type === "edit") delete choices[action.requirementId];
      set({ project: updated, choices });
    } else {
      const result = await api.generate(project);
      const next: Draft = {
        ...result,
        brief: result.brief.split("\n## Deliverables checklist\n")[0].trimEnd(),
        revision: project.revision,
        dirty: false,
        checked: result.deliverables.map(() => false),
      };
      set(
        draft
          ? { preview: next, showBrief: true }
          : { draft: next, showBrief: true },
      );
    }
    return true;
  } catch (error) {
    set({
      error:
        error instanceof Error ? error.message : "Request failed. Try again.",
    });
    return false;
  } finally {
    set({ busy: undefined });
  }
}
export function updateDraft(change: Partial<Draft>) {
  const { draft } = useProject.getState();
  if (draft) set({ draft: { ...draft, ...change, dirty: true } });
}
