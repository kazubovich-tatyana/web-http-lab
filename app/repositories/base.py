from typing import Generic, TypeVar, Type, Sequence

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select, update, delete, func
from sqlalchemy.exc import SQLAlchemyError, IntegrityError, OperationalError
from sqlalchemy.sql import Executable
from sqlalchemy.engine import Result

from app.models import BaseModel as Base
from app.exceptions import RepositoryError, DataExistsError

# create generics
ModelType = TypeVar('ModelType', bound=Base)
CreateSchemaType = TypeVar('CreateSchemaType', bound=BaseModel)
UpdateSchemaType = TypeVar('UpdateSchemaType', bound=BaseModel)

# make BaseRepository as a generic
class BaseRepository(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    def __init__(self, model: Type[ModelType], db: AsyncSession):
        self.model = model
        self.db = db

    async def _execute_(self, stmt: Executable, error_context: str) -> Result:
        try:
            return await self.db.execute(stmt)
        except OperationalError as e:
            raise RepositoryError(f"database isn't available:{e}") from e
        except SQLAlchemyError as e:
            raise RepositoryError(f'DataBase {error_context} Error:{e}') from e

    async def get_by_id(self, obj_id: int) ->ModelType | None:
        stmt = (
            select(self.model)
            .where(self.model.id == obj_id)
        )
        result = await self._execute_(stmt, 'get by id')
        return result.scalar_one_or_none()

    async def get_all(self, limit:int = 20, offset: int = 0) -> tuple[Sequence[ModelType], int]:
        stmt = (
            select(self.model)
            .order_by(self.model.id)
            .limit(limit)
            .offset(offset)
        )
        stmt_total = select(func.count().select_from(self.model))
        result = await self._execute_(stmt, 'get all')
        total = await self._execute_(stmt_total, 'get all')
        return result.scalars().all(), total.scalar_one()

    async def create(self, schema: CreateSchemaType) -> ModelType:
        stmt = (
            insert(self.model)
            .values(**schema.model_dump())
            .returning(self.model)
        )
        try:
            result = await self.db.execute(stmt)
            await self.db.commit()
            return result.scalar_one()
        except IntegrityError as e:
            await self.db.rollback()
            raise DataExistsError() from e
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise RepositoryError(f'Database create error: {e}') from e

    async def update(self, obj_id: int, schema: UpdateSchemaType) -> ModelType | None:
        update_data = schema.model_dump(exclude_unset=True)
        if not update_data:
            return await self.get_by_id(obj_id)

        stmt = (
            update(self.model)
            .where(self.model.id == obj_id)
            .values(**update_data)
            .returning(self.model)
        )
        try:
            result = await self.db.execute(stmt)
            await self.db.commit()
            return result.scalar_one_or_none()
        except IntegrityError as e:
            await self.db.rollback()
            raise DataExistsError('Update violates constraints') from e
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise RepositoryError(f'Database update error: {e}') from e

    async def delete(self, obj_id:int)->bool:
        stmt = (
            delete(self.model)
            .where(self.model.id == obj_id)
            .returning(self.model.id)
        )
        try:
            result = await self.db.execute(stmt)
            await self.db.commit()
            return result.scalar_one_or_none() is not None
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise RepositoryError(f'Database delete error: {e}') from e

