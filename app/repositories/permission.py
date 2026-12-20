from datetime import datetime
from collections.abc import Sequence

from sqlalchemy import select, or_, Select, delete, func, and_
from sqlalchemy.dialects.postgresql import insert

from app.models import NotePermissionsModel, AccessStatus
from app.repositories.base import BaseRepository
from app.schemas import PermissionCreate, PermissionResponse


class PermissionRepository(BaseRepository[NotePermissionsModel, PermissionCreate, PermissionResponse]):
    def _form_select_stmt(
        self,
        user_id: int | None = None,
        note_id: int | None = None,
        active_only: bool = True
    ) -> Select:
        stmt = select(self.model)
        if user_id is not None:
            stmt = stmt.where(self.model.user_id == user_id)
        if note_id is not None:
            stmt = stmt.where(self.model.note_id == note_id)
        if active_only:
            stmt = stmt.where(
                or_(
                    self.model.expires_at.is_(None),
                    self.model.expires_at > func.now()
                )
            )
        return stmt

    async def get_permission(
        self,
        user_id: int,
        note_id: int,
        active_only: bool = True
    ) -> NotePermissionsModel | None:
        stmt = self._form_select_stmt(user_id=user_id, note_id=note_id, active_only=active_only)
        result = await self._execute(stmt, 'get permission')
        return result.scalar_one_or_none()

    async def has_permission(
        self,
        user_id: int,
        note_id: int,
        access_status: AccessStatus,
        active_only: bool = True
    ) -> bool:
        permission = await self.get_permission(user_id, note_id, active_only)
        return permission is not None and permission.access_status.satisfies(access_status)

    async def get_note_permissions(self, note_id: int, active_only: bool = True) -> Sequence[NotePermissionsModel]:
        stmt = self._form_select_stmt(note_id=note_id, active_only=active_only)
        result = await self._execute(stmt, 'get note permissions')
        return result.scalars().all()

    async def get_user_permissions(self, user_id: int, active_only: bool = True) -> Sequence[NotePermissionsModel]:
        stmt = self._form_select_stmt(user_id=user_id, active_only=active_only)
        result = await self._execute(stmt, 'get user permissions')
        return result.scalars().all()

    async def get_count_by_access(self, user_id: int) -> dict[AccessStatus, int]:
        stmt = (
            select(self.model.access_status, func.count())
            .select_from(self.model)
            .where(
                and_(
                    self.model.user_id == user_id,
                    or_(
                        self.model.expires_at.is_(None),
                        self.model.expires_at > func.now()
                    )
                )
            )
            .group_by(self.model.access_status)
        )
        result = await self._execute(stmt, 'get count shared notes')
        return {access: count for access, count in result.all()}

    async def grant_or_update_permission(
        self,
        user_id: int,
        note_id: int,
        access_status: AccessStatus,
        expires_at: datetime | None = None,
    ) -> NotePermissionsModel:
        stmt = insert(self.model).values(
            user_id=user_id,
            note_id=note_id,
            access_status=access_status,
            expires_at=expires_at,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=['user_id', 'note_id'],
            set_={
                'expires_at': stmt.excluded.expires_at,
                'access_status': stmt.excluded.access_status,
            }
        ).returning(self.model)
        result = await self._execute_write(stmt, 'grant or update permission')
        return result.scalar_one()

    async def revoke_permission(self, user_id: int, note_id: int) -> bool:
        stmt = (
            delete(self.model)
            .where(self.model.user_id == user_id, self.model.note_id == note_id)
            .returning(self.model.id)
        )
        result = await self._execute_write(stmt, 'revoke permission')
        return result.scalar_one_or_none() is not None

    async def revoke_note_permissions(self, note_id: int) -> int:
        stmt = (
            delete(self.model)
            .where(self.model.note_id == note_id)
        )
        result = await self._execute_write(stmt, 'revoke note permissions')
        return result.rowcount or 0

    async def clear_expired(self) -> int:
        stmt = delete(self.model).where(self.model.expires_at <= func.now())
        result = await self._execute_write(stmt, 'clear expired')
        return result.rowcount or 0

