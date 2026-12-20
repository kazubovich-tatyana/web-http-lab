from datetime import datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field, ConfigDict, model_validator, field_validator
from sqlalchemy import Row

from app.enums import NoteStatus, AccessStatus, CurrentRole
from app.models import NotesModel
from app.exceptions import ValidationError

T = TypeVar('T', bound=BaseModel)


class Pagination(BaseModel, Generic[T]):
    total: int
    limit: int
    offset: int
    items: list[T]


# schemas for users
# ---------------------------------------------------
class UserBase(BaseModel):
    name: str = Field(max_length=25)
    login: str = Field(max_length=25)


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=64)


class UserCreateDB(UserBase):
    password_hash: str


class UserUpdate(BaseModel):
    name: str | None = Field(max_length=25, default=None)
    login: str | None = Field(max_length=25, default=None)


class PasswordChange(BaseModel):
    old_password: str = Field(min_length=8, max_length=64)
    new_password: str = Field(min_length=8, max_length=64)


class UserPasswordUpdateDB(BaseModel):
    password_hash: str


class UserResponse(UserBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


class UserFullResponse(UserResponse):
    created_at: datetime
    total_own_notes: int
    shared_with_me_count: int
    recent_notes: list['OwnNoteResponse']
    count_by_status: dict[NoteStatus, int]
    count_by_access: dict[AccessStatus, int]


# schemas for tags
# ------------------------------------------------------------
class TagBase(BaseModel):
    tag: str = Field(min_length=1, max_length=50)
    @field_validator('tag')
    def field_validate(cls, value: str) -> str:
        result = value.strip().lower()
        if not result:
            raise ValidationError('tag cannot be empty')
        return result

class TagCreate(TagBase):
    pass


class TagUpdate(BaseModel):
    pass


class TagResponse(TagBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# schemas for permission
# ------------------------------------------------------
class PermissionBase(BaseModel):
    user_id: int
    access_status: AccessStatus = AccessStatus.READER
    expires_at: datetime | None = None


class PermissionCreate(PermissionBase):
    note_id: int


class PermissionResponse(PermissionBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class PermissionResponseWithUser(BaseModel):
    access_status: AccessStatus
    expires_at: datetime | None = None
    user: UserResponse
    model_config = ConfigDict(from_attributes=True)


# schemas for notes
# -----------------------------------------------------
class NoteBase(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    status: NoteStatus = NoteStatus.DRAFT


class NoteCreate(NoteBase):
    author_id: int
    content: str


class NoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=80)
    content: str | None = Field(default=None, min_length=1)
    status: NoteStatus | None = None


class NoteResponse(NoteBase):
    id: int
    created_at: datetime
    content_preview: str
    tags: list[TagResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def get_validate_dict(cls, note: NotesModel, content_preview: str) -> dict[str, Any]:
        return {
            'id': note.id,
            'created_at': note.created_at,
            'content_preview': content_preview,
            'tags': note.tags,
            'title': note.title,
            'status': note.status,
        }


class OwnNoteResponse(NoteResponse):
    is_shared: bool

    @model_validator(mode='before')
    def validate_note(cls, data: Any) -> Any:
        if isinstance(data, Row):
            note, content_preview, is_shared = data
            validate_dict = cls.get_validate_dict(note, content_preview)
            validate_dict['is_shared'] = is_shared
            return validate_dict
        return data


class AccessibleNoteResponse(NoteResponse):
    author: UserResponse
    current_role: CurrentRole

    @model_validator(mode='before')
    def validate_note(cls, data: Any) -> Any:
        if isinstance(data, Row):
            note, content_preview, access_status = data
            if access_status is None:
                current_role = CurrentRole.OWNER
            else:
                current_role = CurrentRole(access_status.value)
            validate_dict = cls.get_validate_dict(note, content_preview)
            validate_dict['current_role'] = current_role
            validate_dict['author'] = note.author
            return validate_dict
        return data


class NoteFullResponse(NoteBase):
    content: str
    tags: list[TagResponse] = Field(default_factory=list)
    access_grants: list[PermissionResponseWithUser] | None = None
    current_role: CurrentRole
    id: int
    created_at: datetime
    author: UserResponse

    model_config = ConfigDict(from_attributes=True)



