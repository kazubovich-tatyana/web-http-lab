from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict

from app.enums import NoteStatus, AccessStatus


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
    name: Optional[str] = Field(max_length=25, default=None)
    login: Optional[str] = Field(max_length=25, default=None)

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
    recent_notes: list['NoteResponse']
    count_by_status: dict[NoteStatus, int]
    count_by_access: dict[AccessStatus, int]



class UserPagination(BaseModel):
    total: int
    limit: int
    offset: int
    users: list[UserResponse]

#schemas for tags
#------------------------------------------------------------
class TagBase(BaseModel):
    tag: str = Field(max_length=50)

class TagCreate(TagBase):
    pass

class TagUpdate(BaseModel):
    pass

class TagResponse(TagBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class TagPagination(BaseModel):
    total: int
    limit: int
    offset: int
    tags: list[TagResponse]

#schemas for permission
#------------------------------------------------------
class PermissionBase(BaseModel):
    user_id: int
    access_status: AccessStatus=AccessStatus.READER
    expires_at: Optional[datetime] = Field(default=None)

class PermissionCreate(PermissionBase):
    note_id: int

class PermissionResponse(PermissionBase):
    id: int

    model_config = ConfigDict(from_attributes=True)

# schemas for notes
#-----------------------------------------------------
class NoteBase(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    content: str
    status: NoteStatus = NoteStatus.DRAFT


class NoteCreate(NoteBase):
    author_id: int

class NoteUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=80)
    content: Optional[str] = Field(default=None, min_length=1)
    status: Optional[NoteStatus] = Field(default=None)

class NoteResponse(NoteBase):
    id: int
    created_at: datetime
    author_id: int

    model_config = ConfigDict(from_attributes=True)

class NoteFullResponse(NoteResponse):
    author: UserResponse
    tags: list[TagResponse] = Field(default_factory=list)
    access_grants: list[PermissionResponse] = Field(default_factory=list)




class NotePagination(BaseModel):
    total: int
    limit: int
    offset: int
    notes: list[NoteResponse]



