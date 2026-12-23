from typing import Literal

from pydantic import BaseModel, ConfigDict, NonNegativeInt, model_validator


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


SourceType = Literal["request", "reply"]
RequirementStatus = Literal["confirmed", "unclear", "missing"]
ReviewStatus = Literal["pending", "accepted", "rejected", "edited"]
Origin = Literal["request", "reply", "manual"]
Priority = Literal["high", "medium", "low"]
QuestionStatus = Literal["open", "resolved"]
Mode = Literal["live", "demo"]
Ok = Literal["ok"]


class Source(Contract):
    id: str
    type: SourceType
    text: str


class Evidence(Contract):
    sourceId: str
    quote: str
    start: int
    end: int
    verified: bool


class Requirement(Contract):
    id: str
    category: str
    title: str
    value: str | None
    status: RequirementStatus
    reviewStatus: ReviewStatus
    origin: Origin
    reason: str
    evidence: list[Evidence]
    suggestedOptions: list[str]

    @model_validator(mode="after")
    def missing_has_no_claim(self):
        if self.status == "missing" and (self.value is not None or self.evidence):
            raise ValueError("Missing decisions cannot have evidence or a value")
        return self


class Question(Contract):
    id: str
    requirementIds: list[str]
    text: str
    priority: Priority
    status: QuestionStatus
    suggestedOptions: list[str]


class ProposedUpdate(Contract):
    id: str
    questionId: str
    requirementId: str
    baseRevision: NonNegativeInt
    previousValue: str | None
    proposedValue: str | None
    proposedStatus: RequirementStatus
    evidence: list[Evidence]
    reason: str


class ChangeRecord(Contract):
    id: str
    requirementId: str
    previousValue: str | None
    newValue: str | None
    previousStatus: RequirementStatus
    newStatus: RequirementStatus
    evidence: list[Evidence]
    timestamp: str
    revision: NonNegativeInt


class Project(Contract):
    projectId: str
    revision: NonNegativeInt
    projectType: str
    sources: list[Source]
    requirements: list[Requirement]
    questions: list[Question]
    pendingUpdates: list[ProposedUpdate]
    changeLog: list[ChangeRecord]
    warnings: list[str]

    @model_validator(mode="after")
    def links(self):
        def ids(records):
            keys = {x.id for x in records}
            if len(keys) != len(records) or any(not k.strip() for k in keys):
                raise ValueError("Invalid or duplicate ID")
            return keys

        sources = ids(self.sources)
        requirements = ids(self.requirements)
        questions = ids(self.questions)
        ids(self.pendingUpdates)
        ids(self.changeLog)
        for item in [*self.requirements, *self.pendingUpdates, *self.changeLog]:
            if any(e.sourceId not in sources for e in item.evidence):
                raise ValueError("Unknown source")
        for q in self.questions:
            if (
                not q.requirementIds
                or len(q.requirementIds) != len(set(q.requirementIds))
                or not set(q.requirementIds) <= requirements
            ):
                raise ValueError("Unknown requirement")
        for u in self.pendingUpdates:
            if (
                u.baseRevision != self.revision
                or u.questionId not in questions
                or u.requirementId not in requirements
            ):
                raise ValueError("Invalid proposal")
        for c in self.changeLog:
            if c.requirementId not in requirements or c.revision > self.revision:
                raise ValueError("Invalid change")
        return self


class Analysis(Contract):
    project: Project
    warnings: list[str]


class ErrorResponse(Contract):
    code: str
    message: str
    retryable: bool
    details: dict | None


class Health(Contract):
    status: Ok
    mode: Mode


class Request(Contract):
    client_request: str
