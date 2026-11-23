from sqlalchemy.ext.asyncio.session import AsyncSession
from sqlalchemy import select, func, or_, exists
from sqlalchemy.orm import selectinload, joinedload, with_loader_criteria
from sqlalchemy.sql.base import ExecutableOption

from app.models import UsersModel, NotePermissionsModel, NotesModel
from app.repositories.base import BaseRepository
from app.schemas import UserCreateDB, UserUpdate

class UserRepository(BaseRepository[UsersModel, UserCreateDB, UserUpdate]):
    def __init__(self, db: AsyncSession):
        super().__init__(UsersModel, db)

    async def get_by_login(self, login: str) -> UsersModel | None:
        stmt = (
            select(self.model)
            .where(self.model.login == login)
        )
        result = await self._execute_(stmt, 'get user by login')
        return result.scalar_one_or_none()


    async def check_exists(self, login: str) -> bool:
        stmt = select(exists().where(self.model.login == login))
        result = await self._execute_(stmt, 'check user by login')
        return bool(result.scalar_one_or_none())

    async def get_by_id_with_notes(self, user_id: int) -> UsersModel | None:
        stmt = (
            select(self.model)
            .where(self.model.id == user_id)
            .options(selectinload(self.model.notes))
        )
        result = await self._execute_(stmt, 'get by id with notes')
        return result.scalar_one_or_none()



    async def get_by_id_with_shared_notes(self, user_id: int, include_expired: bool = False) -> UsersModel | None:
        # load shared notes with author
        options: list[ExecutableOption] = [
            selectinload(self.model.shared_access)
            .joinedload(NotePermissionsModel.note)
            .joinedload(NotesModel.author)
        ]
        # exclude expired accesses
        if not include_expired:
            options.append(
                with_loader_criteria(
                    NotePermissionsModel,
                    or_(
                        NotePermissionsModel.expires_at.is_(None),
                        NotePermissionsModel.expires_at > func.now(),
                    ),
                )
            )
        stmt = (
            select(self.model)
            .where(self.model.id == user_id)
            .options(*options)
        )
        result = await self._execute_(stmt, 'get by id with shared notes')
        return result.scalar_one_or_none()



