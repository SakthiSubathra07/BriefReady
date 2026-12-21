from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.routes import brief, review
from app.routes.analyze import router
from app.schemas.project import ErrorResponse
from app.services.llm_client import Failure

app = FastAPI(title="BriefReady")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    expose_headers=["X-Max-Request-Length"],
)
app.include_router(router)
app.include_router(review.router)
app.include_router(brief.router)


@app.exception_handler(Failure)
async def failure(request, exc):
    error = ErrorResponse(
        code=exc.code, message=str(exc), retryable=exc.retryable, details=None
    )
    return JSONResponse(error.model_dump(), status_code=exc.status)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return await failure(
        request,
        Failure(
            422,
            "invalid_input",
            "Check the project snapshot and required fields at "
            + ".".join(map(str, exc.errors()[0]["loc"])),
        ),
    )
