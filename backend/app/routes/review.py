from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter
from pydantic import Field, StringConstraints

from app.core.state_validator import snapshot
from app.schemas.project import Contract, Project, Requirement
from app.services.llm_client import Failure

router = APIRouter(prefix="/api")
Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
]


class Update(Contract):
    type: Literal["accept", "reject", "undo"]
    requirementId: Text


class Edit(Contract):
    type: Literal["edit"]
    requirementId: Text
    title: Text
    value: Text


class Add(Contract):
    type: Literal["add"]
    title: Text
    value: Text


class Review(Contract):
    project: Project
    reviewActions: list[Annotated[Update | Edit | Add, Field(discriminator="type")]] = (
        Field(min_length=1, max_length=100)
    )


@router.post("/review")
def review(body: Review) -> Project:
    project = snapshot(body.project)
    if project.pendingUpdates:
        raise Failure(409, "pending", "Finish reviewing the client reply first.")
    items = {r.id: r for r in project.requirements}
    for action in body.reviewActions:
        if isinstance(action, Add):
            item = Requirement(
                id=f"R-{uuid4()}",
                title=action.title,
                value=action.value,
                category="manual",
                origin="manual",
                reviewStatus="edited",
                status="unclear",
                reason="Freelancer addition awaiting client confirmation.",
                evidence=[],
                suggestedOptions=[],
            )
            project.requirements.append(item)
            items[item.id] = item
            continue
        r = items.get(action.requirementId)
        if not r:
            raise Failure(422, "unknown_requirement", "Select an existing requirement.")
        if (r.reviewStatus == "rejected") != (action.type == "undo") or (
            action.type == "accept" and r.reviewStatus == "accepted"
        ):
            raise Failure(
                422,
                "invalid_transition",
                "That action is unavailable for this review status.",
            )
        if isinstance(action, Edit):
            r.title = action.title
            r.value = action.value
            r.origin = "manual"
            r.reviewStatus = "edited"
            r.status = "unclear"
            r.reason = "Freelancer edit. Any original quotes are for reference only."
            r.suggestedOptions = []
        elif action.type == "undo":
            r.reviewStatus = "edited" if r.origin == "manual" else "pending"
        else:
            r.reviewStatus = "accepted" if action.type == "accept" else "rejected"
    project.revision += 1
    return snapshot(project)
