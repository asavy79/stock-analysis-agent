from pydantic import BaseModel
from typing import Optional


class ChatMessage(BaseModel):
    """Request model for chat messages."""
    message: str
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    """Response model for chat messages."""
    analysis: str
    current_price: Optional[str] = None
    key_metrics: Optional[str] = None
    session_id: str

