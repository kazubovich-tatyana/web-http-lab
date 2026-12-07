from sqlalchemy.ext.asyncio.session import AsyncSession
from sqlalchemy import select, func, or_, exists

from app.models import UsersModel, NotePermissionsModel, NotesModel
from app.repositories.base import BaseRepository
from app.schemas import UserCreateDB, UserUpdate, UserPasswordUpdateDB

class UserRepository(BaseRepository[UsersModel, UserCreateDB, UserUpdate | UserPasswordUpdateDB]):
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







