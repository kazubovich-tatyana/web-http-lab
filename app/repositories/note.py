from collections.abc import Sequence

from sqlalchemy import select, or_, and_, func, Select, case, exists, Row, Label
from sqlalchemy.orm import selectinload, joinedload, with_loader_criteria, defer
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.models import NotesModel, NotePermissionsModel, TagsModel
from app.repositories.base import BaseRepository
from app.schemas import NoteCreate, NoteUpdate
from app.exceptions import DataExistsError, RepositoryError
from app.enums import NoteStatus, AccessStatus


class NoteRepository(BaseRepository[NotesModel, NoteCreate, NoteUpdate]):

    def _stmt_pagination(self, stmt: Select, limit: int, offset: int) -> Select:
        stmt = (
            stmt.order_by(self.model.created_at.desc(), self.model.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return stmt

    def _get_content_preview(self) -> Label[str]:
        content_preview = (
            case(
                (func.length(self.model.content) <= 150, self.model.content),
                else_=func.concat(func.left(self.model.content, 150), '...'),
            )
            .label('content_preview')
        )
        return content_preview

    def _get_is_shared(self) -> Label[bool]:
        is_shared = (
            exists(
                select(1).where(
                    self.model.id == NotePermissionsModel.note_id,
                    or_(NotePermissionsModel.expires_at > func.now(),
                        NotePermissionsModel.expires_at.is_(None))
                )
            )
            .label('is_shared')
        )
        return is_shared

    async def get_whole_note_by_id(self, note_id: int) -> NotesModel | None:
        stmt = (
            select(self.model)
            .where(self.model.id == note_id)
            .options(
                joinedload(self.model.author),
                selectinload(self.model.tags),
                selectinload(self.model.access_grants).joinedload(NotePermissionsModel.user),
                with_loader_criteria(
                    NotePermissionsModel,
                    or_(
                        NotePermissionsModel.expires_at.is_(None),
                        NotePermissionsModel.expires_at > func.now(),
                    ),
                    include_aliases=True
                )
            )
        )
        result = await self._execute(stmt, 'get full note by id')
        return result.scalar_one_or_none()

    async def get_own_notes(
            self,
            user_id: int,
            limit: int = 100,
            offset: int = 0,
    ) -> tuple[Sequence[Row[tuple[NotesModel, str, bool]]], int]:
        content_preview = self._get_content_preview()
        is_shared = self._get_is_shared()
        stmt = select(self.model).where(self.model.author_id == user_id)
        stmt_total = select(func.count()).select_from(stmt.subquery())
        stmt = stmt.add_columns(content_preview, is_shared)
        stmt = stmt.options(selectinload(self.model.tags), defer(self.model.content))
        stmt = self._stmt_pagination(stmt, limit, offset)
        result = await self._execute(stmt, 'get own notes')
        total = await self._execute(stmt_total, 'get own notes')
        return result.all(), total.scalar_one()

    async def get_shared_notes(
            self,
            user_id: int,
            limit: int = 100,
            offset: int = 0
    ) -> tuple[Sequence[Row[tuple[NotesModel, str, AccessStatus]]], int]:
        content_preview = self._get_content_preview()
        stmt = (
            select(self.model)
            .join(NotePermissionsModel)
            .where(
                NotePermissionsModel.user_id == user_id,
                NotePermissionsModel.user_id != self.model.author_id,
                or_(
                    NotePermissionsModel.expires_at > func.now(),
                    NotePermissionsModel.expires_at.is_(None)
                )
            )
        )
        stmt_total = select(func.count()).select_from(stmt.subquery())
        stmt = stmt.add_columns(content_preview, NotePermissionsModel.access_status)
        stmt = stmt.options(
            selectinload(self.model.tags),
            defer(self.model.content),
            joinedload(self.model.author)
        )
        stmt = self._stmt_pagination(stmt, limit, offset)
        result = await self._execute(stmt, 'get shared notes')
        total = await self._execute(stmt_total, 'get shared notes')
        return result.all(), total.scalar_one()

    async def get_accessible_notes(
            self,
            user_id: int,
            limit: int = 100,
            offset: int = 0
    ) -> tuple[Sequence[Row[tuple[NotesModel, str, AccessStatus | None]]], int]:
        content_preview = self._get_content_preview()

        stmt = (
            select(self.model)
            .outerjoin(
                NotePermissionsModel,
                and_(
                    NotePermissionsModel.note_id == self.model.id,
                    NotePermissionsModel.user_id == user_id,
                    or_(
                        NotePermissionsModel.expires_at > func.now(),
                        NotePermissionsModel.expires_at.is_(None)
                    )
                )
            )
            .where(
                or_(
                    self.model.author_id == user_id,
                    NotePermissionsModel.id.is_not(None)
                )
            )

        )
        stmt_total = select(func.count()).select_from(stmt.subquery())
        stmt = stmt.add_columns(content_preview, NotePermissionsModel.access_status)
        stmt = stmt.options(selectinload(self.model.tags), defer(self.model.content), joinedload(self.model.author))
        stmt = self._stmt_pagination(stmt, limit, offset)
        result = await self._execute(stmt, 'get accessible notes')
        total = await self._execute(stmt_total, 'get accessible notes')
        return result.all(), total.scalar_one()

    async def get_notes_by_tags(
            self,
            user_id: int,
            tag: list[str],
            scope: str = 'all',
            limit: int = 100,
            offset: int = 0
    ) -> tuple[Sequence[NotesModel], int]:
        if not tag:
            return [], 0
        stmt = (
            select(self.model)
            .join(self.model.tags)
            .where(TagsModel.tag.in_(tag))
            .distinct()
        )
        stmt = self._form_stmt_by_scope(stmt, user_id, scope) # rewrite method!!!!
        stmt_total = select(func.count()).select_from(stmt.subquery())
        stmt = stmt.options(joinedload(self.model.author),selectinload(self.model.tags))
        stmt = self._stmt_pagination(stmt, limit, offset)
        total_result = await self._execute(stmt_total, 'get notes by tags')
        result = await self._execute(stmt, 'get notes by tags')
        return result.scalars().all(), total_result.scalar_one()

    async def search_notes_by_phrase(
            self,
            user_id: int,
            search_str: str,
            scope: str = 'all',
            limit: int = 100,
            offset: int = 0
    ) -> tuple[Sequence[Row[tuple[NotesModel, str, AccessStatus | None]]], int]:
        clean_str = (
            search_str
            .strip()
            .replace('\\', '\\\\')
            .replace('%', '\\%')
            .replace('_', '\\_')
        )
        if not clean_str:
            return await self.get_accessible_notes(user_id, limit, offset)

        pattern = f'%{clean_str}%'
        stmt = (
            select(self.model)
            .where(
                or_(
                    self.model.title.ilike(pattern, escape='\\') ,
                    self.model.content.ilike(pattern, escape='\\')
                )
            )
        )
        stmt = self._form_stmt_by_scope(stmt, user_id, scope) # change method
        stmt_total = select(func.count()).select_from(stmt.subquery())
        stmt = stmt.options(joinedload(self.model.author), selectinload(self.model.tags))
        stmt = self._stmt_pagination(stmt, limit, offset)
        total_result = await self._execute(stmt_total, 'search notes by phrase')
        result = await self._execute(stmt, 'search notes by phrase')
        return result.scalars().all(), total_result.scalar_one()

    async def add_tag(self, note_id: int, tag: TagsModel) -> NotesModel | None:
        note = await self.get_note_with_tags(note_id) # !! rewrite method
        if not note:
            return None
        if  tag not in note.tags:
            note.tags.append(tag)
            try:
                await self.db.commit()
            except IntegrityError as e:
                await self.db.rollback()
                raise DataExistsError from e
            except SQLAlchemyError as e:
                await self.db.rollback()
                raise RepositoryError(f'Database add tag error: {e}') from e
        result = await self.get_whole_note_by_id(note_id)
        return result

    async def update_tags(self, note_id: int, tags: list[TagsModel]) -> NotesModel | None:
        note = await self.get_note_with_tags(note_id)
        if not note:
            return None
        note.tags = tags
        try:
            await self.db.commit()
        except IntegrityError as e:
            await self.db.rollback()
            raise DataExistsError from e
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise RepositoryError(f'Database add tag error: {e}') from e
        result = await self.get_whole_note_by_id(note_id)
        return result

    async def remove_tag(self, note_id: int, tag: TagsModel) -> NotesModel | None:
        note = await self.get_note_with_tags(note_id)
        if not note:
            return None
        if  tag in note.tags:
            note.tags.remove(tag)
            try:
                await self.db.commit()
            except IntegrityError as e:
                await self.db.rollback()
                raise DataExistsError from e
            except SQLAlchemyError as e:
                await self.db.rollback()
                raise RepositoryError(f'Database add tag error: {e}') from e
        result = await self.get_whole_note_by_id(note_id)
        return result

    async def get_count_by_status(self, user_id: int) -> dict[NoteStatus, int]:
        stmt = (
            select(self.model.status, func.count())
            .select_from(self.model).
            where(self.model.author_id==user_id)
            .group_by(self.model.status)
        )
        result = await self._execute(stmt, 'get count own notes')
        return {status: count for status, count in result.all()}



