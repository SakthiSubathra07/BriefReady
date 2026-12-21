from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import settings
from app.core.request_limits import RequestLimits, error
from app.routes import brief, reply, review
from app.routes.analyze import router
from app.schemas.project import ErrorResponse
from app.services.llm_client import Failure

app = FastAPI(title="BriefReady")
app.add_middleware(RequestLimits)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        value.strip().rstrip("/")
        for value in settings.frontend_origin.split(",")
        if value.strip() and value.strip() != "*"
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    expose_headers=["X-Max-Request-Length"],
)
app.include_router(router)
app.include_router(review.router)
app.include_router(brief.router)
app.include_router(reply.router)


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
            "Enter a valid request, project snapshot or action. Check required fields and IDs.",
        ),
    )


@app.exception_handler(StarletteHTTPException)
async def http_error(request, exc):
    return error(
        exc.status_code,
        "http_error",
        {404: "Endpoint not found.", 405: "Method not allowed."}.get(
            exc.status_code, "Invalid HTTP request."
        ),
    )
