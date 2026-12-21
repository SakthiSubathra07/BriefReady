from pydantic import Field, NonNegativeInt

from app.core.brief_builder import BriefResult
from app.schemas.project import ChangeRecord, Contract, Project, ProposedUpdate, Source


class ProcessReply(Contract):
    project: Project
    replyText: str


class ReplyResult(Contract):
    source: Source
    proposals: list[ProposedUpdate]
    unmatchedAnswers: list[str]
    warnings: list[str]


class ApplyUpdates(Contract):
    project: Project
    proposals: list[ProposedUpdate] = Field(min_length=1, max_length=100)
    approvedIds: list[str]
    baseRevision: NonNegativeInt


class UpdateResult(BriefResult):
    project: Project
    changeLog: list[ChangeRecord]
