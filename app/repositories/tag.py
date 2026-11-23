from typing import Sequence

from sqlalchemy.ext.asyncio.session import AsyncSession
from sqlalchemy import select, desc, func

from app.models import TagsModel, NoteTagModel
from app.repositories.base import BaseRepository
from app.schemas import TagCreate, TagUpdate


class TagRepository(BaseRepository[TagsModel, TagCreate, TagUpdate]):
    def __int__(self, bd: AsyncSession):
        super().__init__(TagsModel, bd)

    async def get_by_tag(self, name: str) -> TagsModel | None:
        stmt = (
            select(self.model)
            .where(self.model.tag == name)
        )
        result = await self._execute_(stmt, 'get tag by tag')
        return result.scalar_one_or_none()

    async def get_most_popular(self, limit:int=10) -> Sequence[tuple[TagsModel, int]]:
        stmt = (
            select(self.model)
            .join(NoteTagModel, self.model.id == NoteTagModel.tag_id)
            .group_by(self.model.id)
            .order_by(desc(func.count(NoteTagModel.tag_id)))
            .limit(limit)
        )
        result = await self._execute_(stmt, 'get most popular tags')
        return result.scalars().all()


