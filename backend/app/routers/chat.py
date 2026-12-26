from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.chat import ChatMessage
from app.models.match import Match
from app.models.user import User
from app.schemas.chat import ChatCreateRequest, ChatListResponse, ChatMessageResponse
from app.services.chat_moderation import moderate_chat_message
from app.services.rate_limiter import is_chat_rate_limited, record_chat_message_attempt
from app.services.ws_manager import ws_hub

router = APIRouter(prefix="/matches/{match_id}/chat", tags=["Fan Chat"])


@router.get("", response_model=ChatListResponse)
def list_chat_messages(
    match_id: str,
    limit: int = Query(default=100, ge=1, le=300),
    db: Session = Depends(get_db),
):
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Match '{match_id}' not found.")

    rows = (
        db.query(ChatMessage, User.name, User.role)
        .join(User, User.id == ChatMessage.user_id)
        .filter(ChatMessage.match_id == match_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(limit)
        .all()
    )
    rows.reverse()
    messages = [
        ChatMessageResponse(
            id=msg.id,
            match_id=msg.match_id,
            user_id=msg.user_id,
            user_name=name,
            user_role=role,
            text=msg.text,
            created_at=msg.created_at,
        )
        for msg, name, role in rows
    ]
    return ChatListResponse(match_id=match_id, count=len(messages), messages=messages)


@router.post("", response_model=ChatMessageResponse, status_code=status.HTTP_201_CREATED)
async def post_chat_message(
    match_id: str,
    payload: ChatCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Match '{match_id}' not found.")

    text = payload.text.strip()
    if not text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Message cannot be empty.",
        )
    if len(text) > settings.CHAT_MAX_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Message must be {settings.CHAT_MAX_LENGTH} characters or fewer.",
        )

    # 1. Check sliding-window rate limit via Redis (read-only first so blocked spam doesn't bypass)
    limited, retry_after = await is_chat_rate_limited(current_user.id)
    if limited:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"Rate limit exceeded: maximum {settings.CHAT_RATE_LIMIT_MAX} messages "
                f"every {settings.CHAT_RATE_LIMIT_WINDOW_SECONDS} seconds. Please wait a moment."
            ),
            headers={"Retry-After": str(int(retry_after))},
        )

    # 2. AI + rule-based moderation (returns HTTP 422 when blocked)
    moderation = await moderate_chat_message(text)
    if not moderation.allowed:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Message blocked by moderation: {moderation.reason}",
        )

    # 3. Record accepted message against Redis rate limit window
    await record_chat_message_attempt(current_user.id)

    msg = ChatMessage(
        user_id=current_user.id,
        match_id=match_id,
        text=text,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)

    response = ChatMessageResponse(
        id=msg.id,
        match_id=msg.match_id,
        user_id=msg.user_id,
        user_name=current_user.name,
        user_role=current_user.role,
        text=msg.text,
        created_at=msg.created_at,
    )

    await ws_hub.publish_event(
        match_id,
        {
            "type": "chat",
            **response.model_dump(mode="json"),
        },
    )
    return response
