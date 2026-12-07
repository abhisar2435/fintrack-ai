from typing import List
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.ai.agent import process_chat_message
from app.core.config import settings
from app.core.deps import get_current_user
from app.core.rate_limit import rate_limiter
from app.database.connection import get_db
from app.models.conversation import ConversationMessage, ConversationSession
from app.models.user import User
from app.schemas.assistant import (
    ChatMessageOut,
    ChatRequest,
    ChatResponse,
    ConversationSessionOut,
)

router = APIRouter(prefix="/assistant", tags=["AI Financial Assistant"])


@router.post("/chat", response_model=ChatResponse)
def chat_with_assistant(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rate_limiter.check(f"ai:{current_user.id}", settings.AI_RATE_LIMIT_PER_MINUTE)
    (
        session,
        assistant_msg,
        traces,
        structured_data,
        suggested_questions,
        provider_mode,
        limitations,
    ) = process_chat_message(
        db=db,
        user_id=current_user.id,
        currency=current_user.currency,
        message_text=payload.message,
        session_id=payload.session_id,
    )
    return ChatResponse(
        session_id=session.id,
        message=ChatMessageOut.model_validate(assistant_msg),
        tool_executions=traces,
        structured_data=structured_data,
        suggested_questions=suggested_questions,
        provider_mode=provider_mode,
        limitations=limitations,
    )


@router.get("/sessions", response_model=List[ConversationSessionOut])
def list_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sessions = (
        db.query(ConversationSession)
        .filter(ConversationSession.user_id == current_user.id)
        .order_by(ConversationSession.updated_at.desc())
        .limit(30)
        .all()
    )
    out = []
    for s in sessions:
        count = (
            db.query(ConversationMessage)
            .filter(ConversationMessage.session_id == s.id)
            .count()
        )
        out.append(
            ConversationSessionOut(
                id=s.id,
                title=s.title,
                created_at=s.created_at,
                updated_at=s.updated_at,
                message_count=count,
            )
        )
    return out


@router.get("/sessions/{session_id}/messages", response_model=List[ChatMessageOut])
def get_session_messages(
    session_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = (
        db.query(ConversationSession)
        .filter(
            ConversationSession.id == session_id,
            ConversationSession.user_id == current_user.id,
        )
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation session not found.")
    msgs = (
        db.query(ConversationMessage)
        .filter(
            ConversationMessage.session_id == session_id,
            ConversationMessage.user_id == current_user.id,
        )
        .order_by(ConversationMessage.created_at.asc())
        .all()
    )
    return [ChatMessageOut.model_validate(m) for m in msgs]


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(
    session_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = (
        db.query(ConversationSession)
        .filter(
            ConversationSession.id == session_id,
            ConversationSession.user_id == current_user.id,
        )
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation session not found.")
    db.delete(session)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
