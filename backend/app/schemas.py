from datetime import datetime
from typing import Optional, List, Dict, Any

from pydantic import BaseModel

from .models import MeetingStatus


class ActionItem(BaseModel):
    task: str
    owner: Optional[str] = None
    due: Optional[str] = None


class MeetingOut(BaseModel):
    id: str
    filename: str
    status: MeetingStatus
    error: Optional[str] = None
    transcript: Optional[str] = None
    summary: Optional[str] = None
    key_decisions: Optional[List[str]] = None
    action_items: Optional[List[Dict[str, Any]]] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MeetingListItem(BaseModel):
    id: str
    filename: str
    status: MeetingStatus
    created_at: datetime

    class Config:
        from_attributes = True
