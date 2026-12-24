import { create } from "zustand";
import type {
  Project,
  ReviewAction,
  BriefResult,
  ReplyResult,
} from "../types/project";
import * as api from "../services/api";
export interface Draft extends BriefResult {
  revision: number;
  checked: boolean[];
  dirty: boolean;
}
export const useProject = create<{
  labels: Record<string, string>;
  previous?: { project: Project; draft?: Draft };
  text: string;
  project?: Project;
  server?: Awaited<ReturnType<typeof api.health>>;
  busy?: string;
  error?: string;
  choices: Record<string, string>;
  draft?: Draft;
  preview?: Draft;
  showBrief?: boolean;
  reply?: ReplyResult & { matchedQuestions?: Project["questions"] };
  replyText?: string;
}>(() => ({ text: "", choices: {}, labels: {} }));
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
      labels: {},
      previous: undefined,
      reply: undefined,
      replyText: "",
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
  if (!project || busy || useProject.getState().reply) return false;
  set({
    busy: action ? "Saving review…" : "Building draft…",
    error: undefined,
  });
  try {
    if (action) {
      const updated = await api.review(project, action);
      const choices = { ...useProject.getState().choices };
      if (action.type === "edit") delete choices[action.requirementId];
      if (useProject.getState().project !== project) return false;
      set({ project: updated, choices, previous: { project, draft } });
    } else {
      const result = await api.generate(project);
      if (useProject.getState().project !== project) return false;
      const next = makeDraft(result, project.revision);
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

function makeDraft(result: BriefResult, revision: number): Draft {
  return {
    questions: result.questions,
    deliverables: result.deliverables,
    brief: result.brief.split("\n## Deliverables checklist\n")[0].trimEnd(),
    revision,
    dirty: false,
    checked: result.deliverables.map(() => false),
  };
}

export async function processReply() {
  const { project, replyText, busy, draft } = useProject.getState();
  if (!project || !replyText?.trim() || busy || useProject.getState().reply)
    return;
  // A kept draft may number its questions differently from the current revision.
  if (
    draft &&
    draft.revision !== project.revision &&
    /^[ \t]*\d{1,3}[.):][ \t]+(?![ \t]*\[?Q\d+\b)/im.test(replyText)
  ) {
    set({
      error:
        "This draft may have a different question order. Use question IDs such as Q02: instead of list numbers, or regenerate the draft first.",
    });
    return;
  }
  set({ busy: "Matching answers and verifying quotes…", error: undefined });
  try {
    const questions = project.questions.map((q) => ({
      ...q,
      text:
        draft?.revision === project.revision
          ? draft.questions.find((x) => x.id === q.id)?.text.trim() || q.text
          : q.text,
    }));
    const reply = await api.processReply({ ...project, questions }, replyText);
    if (
      useProject.getState().project === project &&
      useProject.getState().replyText === replyText
    ) {
      const matched = new Set(reply.proposals.map((u) => u.questionId));
      // Unrelated draft edits must stay local to the editor.
      const matchedQuestions = questions.map((q, i) =>
        matched.has(q.id) ? q : project.questions[i],
      );
      set({ reply: { ...reply, matchedQuestions } });
    }
  } catch (e) {
    set({ error: e instanceof Error ? e.message : "Could not match reply." });
  } finally {
    set({ busy: undefined });
  }
}
export async function applyReply(approvedIds: string[]) {
  const { project, busy, reply } = useProject.getState();
  if (!project || busy || !reply) return;
  set({ busy: "Applying decisions…", error: undefined });
  try {
    const result = await api.applyUpdates(
      {
        ...project,
        // FastAPI revalidates each proposal against the wording used to match it.
        questions: reply.matchedQuestions ?? project.questions,
        sources: [...project.sources, reply.source],
        pendingUpdates: reply.proposals,
      },
      approvedIds,
    );
    if (
      useProject.getState().project !== project ||
      useProject.getState().reply !== reply
    )
      return;
    const { draft, choices } = useProject.getState();
    const next = makeDraft(result, result.project.revision);
    const remaining = { ...choices };
    for (const u of reply.proposals)
      if (approvedIds.includes(u.id)) delete remaining[u.requirementId];
    set({
      project: approvedIds.length
        ? result.project
        : { ...result.project, questions: project.questions },
      previous: { project, draft },
      choices: remaining,
      reply: undefined,
      replyText: "",
      ...(approvedIds.length
        ? draft?.dirty
          ? { preview: next }
          : { draft: next }
        : {}),
    });
  } catch (e) {
    set({
      error: e instanceof Error ? e.message : "Updates failed. Try again.",
    });
  } finally {
    set({ busy: undefined });
  }
}
