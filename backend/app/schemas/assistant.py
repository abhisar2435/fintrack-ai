from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: Optional[UUID] = None


class ToolExecutionTrace(BaseModel):
    tool_name: str
    arguments: Dict[str, Any]
    status: str  # success | error | blocked
    summary: str
    duration_ms: float


class ChatMessageOut(BaseModel):
    id: UUID
    session_id: UUID
    role: str
    content: str
    tool_calls_json: Optional[Any] = None
    structured_data_json: Optional[Any] = None
    suggested_questions_json: Optional[Any] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatResponse(BaseModel):
    session_id: UUID
    message: ChatMessageOut
    tool_executions: List[ToolExecutionTrace]
    structured_data: Optional[Dict[str, Any]] = None
    suggested_questions: List[str]
    provider_mode: str
    limitations: Optional[str] = None


class ConversationSessionOut(BaseModel):
    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0

    model_config = {"from_attributes": True}
