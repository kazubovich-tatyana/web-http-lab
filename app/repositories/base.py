from typing import Generic, TypeVar, Type, Optional, Sequence

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select, update, delete
from sqlalchemy.exc import SQLAlchemyError, IntegrityError

from app.models import BaseModel as Base
from app.exceptions import RepositoryError, DataExistsError

# create generics
ModelType = TypeVar('ModelType', bound=Base)
CreateSchemaType = TypeVar('CreateSchemaType', bound=BaseModel)
UpdateSchemaType = TypeVar('UpdateSchemaType', bound=BaseModel)

# make BaseRepository as a generic
class BaseRepository(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    def __init__(self, model: Type[ModelType], db:AsyncSession):
        self.model = model
        self.db = db

    async def get_by_id(self, id:int)->Optional[ModelType]:
        stmt = (select(self.model).
                where(self.model.id == id)
                )
        try:
            result = await self.db.execute(stmt)
            return result.scalar_one_or_none()
        except SQLAlchemyError as e:
            raise RepositoryError(f'Database get by id error:{e}') from e

    async def get_all(self, limit:int = 100, offset:int=0)->Sequence[ModelType]:
        stmt = (select(self.model).
                order_by(self.model.id).
                limit(limit).
                offset(offset)
                )
        try:
            result = await self.db.execute(stmt)
            return result.scalars().all()
        except SQLAlchemyError as e:
            raise RepositoryError(f'Database get all error:{e}') from e

    async def create(self, schema:CreateSchemaType)->ModelType:
        stmt = (insert(self.model).
                values(**schema.model_dump()).
                returning(self.model)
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

    async def update(self, id:int, schema:UpdateSchemaType)->Optional[ModelType]:
        update_data = schema.model_dump(exclude_unset=True)
        if not update_data:
            return await self.get_by_id(id)

        stmt = (update(self.model).
                where(self.model.id == id).
                values(**update_data).
                returning(self.model)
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

    async def delete(self, id:int)->bool:
        stmt = (delete(self.model).
                where(self.model.id == id).
                returning(self.model.id)
                )
        try:
            result = await self.db.execute(stmt)
            await self.db.commit()
            return result.scalar_one_or_none() is not None
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise RepositoryError(f'Database delete error: {e}') from e

