export type SourceType = "request" | "reply";
export type RequirementStatus = "confirmed" | "unclear" | "missing";
export type ReviewStatus = "pending" | "accepted" | "rejected" | "edited";
export type Origin = "request" | "reply" | "manual";
export type Priority = "high" | "medium" | "low";
export type QuestionStatus = "open" | "resolved";
export type Mode = "live" | "demo";
export type Ok = "ok";
export interface Source {
  id: string;
  type: SourceType;
  text: string;
}
export interface Evidence {
  sourceId: string;
  quote: string;
  start: number;
  end: number;
  verified: boolean;
}
export interface Requirement {
  id: string;
  category: string;
  title: string;
  value: string | null;
  status: RequirementStatus;
  reviewStatus: ReviewStatus;
  origin: Origin;
  reason: string;
  evidence: Evidence[];
  suggestedOptions: string[];
}
export interface Question {
  id: string;
  requirementIds: string[];
  text: string;
  priority: Priority;
  status: QuestionStatus;
  suggestedOptions: string[];
}
export interface ProposedUpdate {
  id: string;
  questionId: string;
  requirementId: string;
  baseRevision: number;
  previousValue: string | null;
  proposedValue: string | null;
  proposedStatus: RequirementStatus;
  evidence: Evidence[];
  reason: string;
}
export interface ChangeRecord {
  id: string;
  requirementId: string;
  previousValue: string | null;
  newValue: string | null;
  previousStatus: RequirementStatus;
  newStatus: RequirementStatus;
  evidence: Evidence[];
  timestamp: string;
  revision: number;
}
export interface Project {
  projectId: string;
  revision: number;
  projectType: string;
  sources: Source[];
  requirements: Requirement[];
  questions: Question[];
  pendingUpdates: ProposedUpdate[];
  changeLog: ChangeRecord[];
  warnings: string[];
}
export interface Analysis {
  project: Project;
  warnings: string[];
}
export interface ErrorResponse {
  code: string;
  message: string;
  retryable: boolean;
  details: Record<string, unknown> | null;
}
export interface Health {
  status: Ok;
  mode: Mode;
}
export interface Request {
  client_request: string;
}

export type ReviewAction =
  | { type: "accept" | "reject" | "undo"; requirementId: string }
  | { type: "edit"; requirementId: string; title: string; value: string }
  | { type: "add"; title: string; value: string };
export interface BriefResult {
  brief: string;
  deliverables: string[];
  questions: Question[];
}

export interface ReplyResult {
  source: Source;
  proposals: ProposedUpdate[];
  unmatchedAnswers: string[];
  warnings: string[];
}
export interface UpdateResult extends BriefResult {
  project: Project;
  changeLog: ChangeRecord[];
}
