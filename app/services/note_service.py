from typing import Sequence

from sqlalchemy import Row

from app.exceptions import NoteNotFoundError
from app.repositories import (
    NoteRepository,
    UserRepository,
    TagRepository,
    PermissionRepository
)
from app.schemas import (
    NoteFullResponse,
    Pagination,
    OwnNoteResponse,
    AccessibleNoteResponse
)
from app.enums import AccessStatus, CurrentRole
from app.models import NotesModel, NotePermissionsModel


class NoteService:
    TRANS_DICT = {
        AccessStatus.READER: CurrentRole.READER,
        AccessStatus.WRITER: CurrentRole.WRITER,
        AccessStatus.MANAGER: CurrentRole.MANAGER
    }
    DEFAULT_LIMIT = 20
    DEFAULT_OFFSET = 0

    def __init__(
            self,
            note_repo: NoteRepository,
            user_repo: UserRepository,
            tag_repo: TagRepository,
            permission_repo: PermissionRepository
    ):
        self.note_repo = note_repo
        self.user_repo = user_repo
        self.tag_repo = tag_repo
        self.permission_repo = permission_repo

    def _get_current_role(
            self,
            note: NotesModel,
            user_id: int,
            grant: NotePermissionsModel | None
    ) -> CurrentRole | None:
        if note.author_id == user_id:
            return CurrentRole.OWNER
        if grant is None:
            return None
        return self.TRANS_DICT[grant.access_status]

    def _build_pagination(
            self,
            note_rows: Sequence[Row],
            total: int,
            limit: int,
            offset: int
    ) -> Pagination[AccessibleNoteResponse]:
        notes = [AccessibleNoteResponse.model_validate(row) for row in note_rows]
        return Pagination(
            total=total,
            limit=limit,
            offset=offset,
            items=notes
        )

    async def get_full_note_by_id(
            self,
            note_id: int,
            current_user_id: int
    ) -> NoteFullResponse:
        note = await self.note_repo.get_whole_note_by_id(note_id)
        if note is None:
            raise NoteNotFoundError(f'Note with id = {note_id} not found')
        access_grant = None
        for grant in note.access_grants:
            if grant.user_id == current_user_id:
                if access_grant is None or grant.access_status.satisfies(access_grant.access_status):
                    access_grant = grant
        if note.author_id != current_user_id and not access_grant:
            raise NoteNotFoundError(f'Note with id = {note_id} not found')
        current_role = self._get_current_role(note, current_user_id, access_grant)
        if current_role in (CurrentRole.READER, CurrentRole.WRITER):
            access_grants = None
        else:
            access_grants = note.access_grants

        return NoteFullResponse.model_validate(
            {
            'title': note.title,
            'status': note.status,
            'content': note.content,
            'id': note.id,
            'created_at': note.created_at,
            'author': note.author,
            'current_role': current_role,
            'tags': note.tags,
            'access_grants': access_grants
        }
        )

    async def get_my_notes(
            self,
            user_id: int,
            limit: int = DEFAULT_LIMIT,
            offset: int = DEFAULT_OFFSET
    ) -> Pagination[OwnNoteResponse]:
        note_rows, total = await self.note_repo.get_own_notes(
            user_id=user_id,
            limit=limit,
            offset=offset
        )
        notes = [OwnNoteResponse.model_validate(row) for row in note_rows]
        return Pagination(
            total=total,
            limit=limit,
            offset=offset,
            items=notes
        )

    async def get_shared_notes(
            self,
            user_id: int,
            limit: int = DEFAULT_LIMIT,
            offset: int = DEFAULT_OFFSET
    ) -> Pagination[AccessibleNoteResponse]:
        note_rows, total = await self.note_repo.get_shared_notes(
            user_id=user_id,
            limit=limit,
            offset=offset
        )
        return self._build_pagination(
            limit=limit,
            offset=offset,
            note_rows=note_rows,
            total=total
        )

    async def get_accessible_notes(
            self,
            user_id: int,
            limit: int = DEFAULT_LIMIT,
            offset: int = DEFAULT_OFFSET
    ) -> Pagination[AccessibleNoteResponse]:
        note_rows, total = await self.note_repo.get_accessible_notes(
            user_id=user_id,
            limit=limit,
            offset=offset
        )
        return self._build_pagination(
            limit=limit,
            offset=offset,
            note_rows=note_rows,
            total=total
        )