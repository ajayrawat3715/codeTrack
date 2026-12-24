"""AI Coach chatbot endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_optional_current_user
from app.core.database import get_db
from app.models.tables import User
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import generate_chat_reply
from app.services.roadmap_service import RateLimitExceededError, RoadmapConfigError

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat_with_coach(
    payload: ChatRequest,
    request: Request,
    current_user: User | None = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    client_ip = request.client.host if request.client else "unknown"
    try:
        return await generate_chat_reply(
            db,
            messages=payload.messages,
            user=current_user,
            client_ip=client_ip,
            current_page=payload.current_page,
        )
    except RateLimitExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
            headers={"Retry-After": str(exc.retry_after_seconds)},
        ) from exc
    except RoadmapConfigError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Could not reach AI Coach: {exc}",
        ) from exc
