from fastapi import APIRouter

from app.core.brief_builder import BriefResult, build_brief
from app.schemas.project import Contract, Project

router = APIRouter(prefix="/api")


class BriefRequest(Contract):
    project: Project


@router.post("/generate-brief")
def generate_brief(body: BriefRequest) -> BriefResult:
    return build_brief(body.project)
