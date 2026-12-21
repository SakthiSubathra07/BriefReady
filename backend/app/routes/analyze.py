from fastapi import APIRouter, Response

from app.agents.extractor import SAMPLE
from app.config import settings
from app.core.orchestrator import analyze_request
from app.schemas.project import (
    Analysis,
    ErrorResponse,
    Health,
    Request,
)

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
    return await analyze_request(body.client_request)
