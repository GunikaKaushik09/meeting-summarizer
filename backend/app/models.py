import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, DateTime, Enum
from sqlalchemy.types import JSON

from .database import Base


class MeetingStatus(str, enum.Enum):
    UPLOADED = "uploaded"
    TRANSCRIBING = "transcribing"
    SUMMARIZING = "summarizing"
    DONE = "done"
    FAILED = "failed"


def gen_id() -> str:
    return uuid.uuid4().hex


class Meeting(Base):
    __tablename__ = "meetings"

    id = Column(String, primary_key=True, default=gen_id)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)

    status = Column(Enum(MeetingStatus), default=MeetingStatus.UPLOADED, nullable=False)
    error = Column(Text, nullable=True)

    transcript = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    key_decisions = Column(JSON, nullable=True)   # list[str]
    action_items = Column(JSON, nullable=True)    # list[{task, owner, due}]

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
