"""AI Genie chat endpoints (JSON and SSE streaming) routing exclusively through the 8 MCP tools."""

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.ai.gemini_agent import run_genie_agent, stream_genie_agent
from app.api.deps import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat_with_genie(
    payload: ChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatResponse:
    return await run_genie_agent(
        db=db,
        user=user,
        message=payload.message,
        history=[h.model_dump() for h in payload.history],
    )


@router.post("/stream")
async def chat_with_genie_stream(
    payload: ChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Stream tool-call trace badges and reply chunks over Server-Sent Events (G1)."""
    return StreamingResponse(
        stream_genie_agent(
            db=db,
            user=user,
            message=payload.message,
            history=[h.model_dump() for h in payload.history],
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
