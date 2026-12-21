from uuid import uuid4

from fastapi import APIRouter, Response

from app.agents.extractor import SAMPLE, extract
from app.config import settings
from app.schemas.project import (
    Analysis,
    ErrorResponse,
    Evidence,
    Health,
    Project,
    Request,
    Requirement,
    Source,
)
from app.services.llm_client import Failure

router = APIRouter(prefix="/api")


@router.get("/health")
def health(response: Response) -> Health:
    response.headers["X-Max-Request-Length"] = str(settings.max_request_length)
    return Health(status="ok", mode=settings.llm_mode)


@router.get("/sample")
def sample() -> Request:
    return Request(client_request=SAMPLE)


@router.post(
    "/analyze",
    responses={s: {"model": ErrorResponse} for s in (413, 422, 429, 502, 503, 504)},
)
async def analyze(body: Request) -> Analysis:
    text = body.client_request
    if not text.strip():
        raise Failure(422, "empty", "Enter a client request.")
    if len(text) > settings.max_request_length:
        raise Failure(
            413,
            "too_long",
            f"Limit your request to {settings.max_request_length} characters.",
        )
    result = await extract(text)
    source = Source(id="S1", type="request", text=text)
    requirements = [
        Requirement(
            id=f"R{i:02}",
            reviewStatus="pending",
            origin="request",
            suggestedOptions=[],
            evidence=[
                Evidence(
                    sourceId=source.id,
                    quote=item.quote,
                    start=-1,
                    end=-1,
                    verified=False,
                )
            ],
            **item.model_dump(exclude={"quote"}),
        )
        for i, item in enumerate(result.requirements, 1)
    ]
    warnings = ["Preliminary classifications. Quotes have not been verified."]
    project = Project(
        projectId=str(uuid4()),
        revision=0,
        projectType=result.projectType,
        sources=[source],
        requirements=requirements,
        questions=[],
        pendingUpdates=[],
        changeLog=[],
        warnings=warnings,
    )
    return Analysis(project=project, warnings=warnings)
