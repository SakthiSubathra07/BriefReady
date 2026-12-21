from fastapi import APIRouter

from app.core.orchestrator import apply_updates, process_reply
from app.schemas.replies import ApplyUpdates, ProcessReply, ReplyResult, UpdateResult

router = APIRouter(prefix="/api")


@router.post("/process-reply")
async def process(body: ProcessReply) -> ReplyResult:
    return await process_reply(body.project, body.replyText)


@router.post("/apply-updates")
async def apply(body: ApplyUpdates) -> UpdateResult:
    return await apply_updates(body)
