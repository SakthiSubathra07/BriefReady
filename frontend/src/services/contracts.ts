import type {
  Project,
  ReplyResult,
  ProposedUpdate,
  Question,
  Source,
  Evidence,
  UpdateResult,
  ReviewAction,
} from "../types/project";

type Check = (value: unknown) => boolean;
const str: Check = (v) => typeof v === "string";
const id: Check = (v) => typeof v === "string" && !!v.trim();
const num: Check = (v) => Number.isSafeInteger(v);
const revision: Check = (v) => num(v) && Number(v) >= 0;
const nullable: Check = (v) => v === null || str(v);
const one =
  (...choices: string[]): Check =>
  (v) =>
    typeof v === "string" && choices.includes(v);
const list =
  (check: Check): Check =>
  (v) =>
    Array.isArray(v) && v.every(check);
function shape(fields: Record<string, Check>): Check {
  return (v) =>
    !!v &&
    typeof v === "object" &&
    !Array.isArray(v) &&
    Object.keys(v).length === Object.keys(fields).length &&
    Object.entries(fields).every(
      ([key, check]) =>
        Object.hasOwn(v, key) && check((v as Record<string, unknown>)[key]),
    );
}
const rows =
  (fields: Record<string, Check>): Check =>
  (v) =>
    list(shape({ id, ...fields }))(v) &&
    new Set((v as { id: string }[]).map((x) => x.id)).size ===
      (v as unknown[]).length;
const strings = list(str);
const status = one("confirmed", "unclear", "missing");
const source = { id, type: one("request", "reply"), text: id };
const evidence = list(
  shape({
    sourceId: id,
    quote: str,
    start: num,
    end: num,
    verified: (v) => typeof v === "boolean",
  }),
);
const questions = rows({
  requirementIds: list(id),
  text: id,
  priority: one("high", "medium", "low"),
  status: one("open", "resolved"),
  suggestedOptions: strings,
});
const proposals = rows({
  questionId: id,
  requirementId: id,
  baseRevision: revision,
  previousValue: nullable,
  proposedValue: id,
  proposedStatus: one("confirmed", "unclear"),
  evidence,
  reason: str,
});
const changeLog = rows({
  requirementId: id,
  previousValue: nullable,
  newValue: nullable,
  previousStatus: status,
  newStatus: status,
  evidence,
  timestamp: id,
  revision,
});
const project = shape({
  projectId: id,
  revision,
  projectType: id,
  sources: rows(source),
  requirements: rows({
    category: id,
    title: id,
    value: nullable,
    status,
    reviewStatus: one("pending", "accepted", "rejected", "edited"),
    origin: one("request", "reply", "manual"),
    reason: str,
    evidence,
    suggestedOptions: strings,
  }),
  questions,
  pendingUpdates: proposals,
  changeLog,
  warnings: strings,
});
const brief = { brief: id, deliverables: strings, questions };
export const responses = {
  "/health": shape({ status: one("ok"), mode: one("demo", "live") }),
  "/sample": shape({ client_request: id }),
  "/analyze": shape({ project, warnings: strings }),
  "/review": project,
  "/generate-brief": shape(brief),
  "/process-reply": shape({
    source: shape(source),
    proposals,
    unmatchedAnswers: strings,
    warnings: strings,
  }),
  "/apply-updates": shape({ ...brief, project, changeLog }),
};
export function ensure(valid: unknown): asserts valid {
  if (!valid)
    throw Error(
      "Unexpected backend response. Your previous work is unchanged.",
    );
}
function same(a: unknown, b: unknown): boolean {
  if (a === b) return true;
  if (
    !a ||
    !b ||
    typeof a !== "object" ||
    typeof b !== "object" ||
    Array.isArray(a) !== Array.isArray(b)
  )
    return false;
  return (
    Object.keys(a).length === Object.keys(b).length &&
    Object.entries(a).every(
      ([k, v]) =>
        Object.hasOwn(b, k) && same(v, (b as Record<string, unknown>)[k]),
    )
  );
}
function verify(e: Evidence, sources: Source[]) {
  const s = sources.find((s) => s.id === e.sourceId);
  ensure(
    s &&
      (e.verified
        ? e.start >= 0 &&
          e.end <= s.text.length &&
          e.end > e.start &&
          s.text.slice(e.start, e.end) === e.quote
        : e.start === -1 && e.end === -1),
  );
}
export function checkQuestions(qs: Question[], p: Project) {
  for (const q of qs) {
    const original = p.questions.find((x) => x.id === q.id);
    ensure(
      original &&
        q.requirementIds.length &&
        new Set(q.requirementIds).size === q.requirementIds.length &&
        q.requirementIds.every(
          (i) =>
            original.requirementIds.includes(i) &&
            p.requirements.some((r) => r.id === i),
        ),
    );
  }
}
export function checked(p: Project) {
  ensure(
    p.sources[0]?.type === "request" &&
      p.sources.slice(1).every((s) => s.type === "reply") &&
      !p.pendingUpdates.length,
  );
  checkQuestions(p.questions, p);
  for (const r of p.requirements) {
    r.evidence.forEach((e) => verify(e, p.sources));
    if (r.status === "confirmed")
      ensure(
        r.origin !== "manual" &&
          r.reviewStatus !== "edited" &&
          r.category !== "conflict" &&
          r.evidence.length &&
          r.evidence.every(
            (e) =>
              e.verified &&
              p.sources.some((s) => s.id === e.sourceId && s.type === r.origin),
          ),
      );
    if (r.status === "missing") ensure(r.value === null && !r.evidence.length);
  }
  for (const c of p.changeLog) {
    ensure(
      c.revision <= p.revision &&
        p.requirements.some((r) => r.id === c.requirementId),
    );
    c.evidence.forEach((e) => verify(e, p.sources));
  }
  return p;
}
export function checkReply(reply: ReplyResult, p: Project, text: string) {
  ensure(
    reply.source.type === "reply" &&
      reply.source.text === text &&
      !p.sources.some((s) => s.id === reply.source.id),
  );
  const targets = new Set<string>();
  for (const u of reply.proposals) {
    const r = p.requirements.find((r) => r.id === u.requirementId);
    ensure(
      r &&
        r.reviewStatus !== "rejected" &&
        r.value === u.previousValue &&
        u.baseRevision === p.revision &&
        !targets.has(r.id) &&
        p.questions.some(
          (q) => q.id === u.questionId && q.requirementIds.includes(r.id),
        ),
    );
    targets.add(r.id);
    ensure(
      u.evidence.length === 1 &&
        u.evidence[0].verified &&
        u.evidence[0].quote === u.proposedValue,
    );
    verify(u.evidence[0], [reply.source]);
  }
}
function successor(
  old: Project,
  next: Project,
  increment: number,
  targets: string[],
  added = 0,
) {
  checked(next);
  ensure(
    old.projectId === next.projectId &&
      old.projectType === next.projectType &&
      next.revision === old.revision + increment &&
      same(old.sources, next.sources) &&
      old.requirements.length + added === next.requirements.length,
  );
  for (const r of old.requirements) {
    const now = next.requirements.find((x) => x.id === r.id);
    ensure(now && (targets.includes(r.id) || same(r, now)));
  }
  for (const q of old.questions) {
    const now = next.questions.find((x) => x.id === q.id);
    ensure(
      now &&
        same(now.requirementIds, q.requirementIds) &&
        (q.requirementIds.some((i) => targets.includes(i)) || same(now, q)),
    );
  }
  ensure(
    next.questions.length === old.questions.length &&
      same(old.changeLog, next.changeLog.slice(0, old.changeLog.length)),
  );
}
export function checkReview(old: Project, next: Project, a: ReviewAction) {
  successor(
    old,
    next,
    1,
    a.type === "add" ? [] : [a.requirementId],
    Number(a.type === "add"),
  );
  ensure(
    same(old.changeLog, next.changeLog) && same(old.questions, next.questions),
  );
  if (a.type === "add" || a.type === "edit") {
    const r = next.requirements.find((r) =>
      a.type === "add"
        ? !old.requirements.some((x) => x.id === r.id)
        : r.id === a.requirementId,
    );
    ensure(
      r &&
        r.origin === "manual" &&
        r.reviewStatus === "edited" &&
        r.status === "unclear" &&
        r.title === a.title &&
        r.value === a.value,
    );
  } else {
    const r = old.requirements.find((r) => r.id === a.requirementId);
    const reviewStatus =
      a.type === "accept"
        ? "accepted"
        : a.type === "reject"
          ? "rejected"
          : r?.origin === "manual"
            ? "edited"
            : "pending";
    ensure(
      r &&
        same(
          { ...r, reviewStatus },
          next.requirements.find((x) => x.id === r.id),
        ),
    );
  }
}
export function checkApply(old: Project, data: UpdateResult, ids: string[]) {
  const p = data.project;
  const selected: ProposedUpdate[] = old.pendingUpdates.filter((u) =>
    ids.includes(u.id),
  );
  ensure(selected.length === ids.length);
  successor(
    old,
    p,
    Number(!!ids.length),
    selected.map((u) => u.requirementId),
  );
  checkQuestions(data.questions, p);
  ensure(
    same(data.changeLog, p.changeLog) &&
      p.changeLog.length === old.changeLog.length + ids.length,
  );
  for (const u of selected) {
    const r = p.requirements.find((x) => x.id === u.requirementId);
    const c = p.changeLog.find((x) => x.id === u.id);
    ensure(
      r &&
        c &&
        r.origin === "reply" &&
        r.reviewStatus === "accepted" &&
        r.status === u.proposedStatus &&
        r.value === u.proposedValue &&
        same(r.evidence[0], u.evidence[0]) &&
        c.revision === p.revision &&
        c.requirementId === r.id &&
        c.previousValue === u.previousValue &&
        c.newValue === r.value &&
        c.newStatus === r.status &&
        same(c.evidence, u.evidence),
    );
  }
}
