from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


# Create Enum for status
# -----------------------------------------------------------------------------
class NoteStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    REVIEWED = "reviewed"


# schemas for users
# -----------------------------------------------------------------------------
class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)


class UserResponse(BaseModel):
    id: int
    name: str


# schemas for notes
# -----------------------------------------------------------------------------
class NoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=50)
    content: str = Field(min_length=1, max_length=1500)
    status: NoteStatus = NoteStatus.DRAFT
    user_id: int


class NoteResponse(BaseModel):
    id: int
    title: str
    content: str
    status: NoteStatus
    time_created: datetime
    user_id: int


class NotePagination(BaseModel):
    total: int
    limit: int
    offset: int
    notes: list[NoteResponse]


class NoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=50)
    content: str | None = Field(default=None, min_length=1, max_length=1500)
    status: NoteStatus | None = Field(default=None)

