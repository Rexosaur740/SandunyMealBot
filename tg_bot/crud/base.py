from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Base


class CRUDBase[ModelT: Base]:
    def __init__(self, model: type[ModelT]):
        self.model = model

    async def get(self, session: AsyncSession, statement: Select):
        return (await session.execute(statement)).scalars().first()

    async def get_by_id(self, id: int, session: AsyncSession):
        statement = select(self.model).where(self.model.id == id)
        return await self.get(session=session, statement=statement)

    async def get_multi(self, session: AsyncSession, statement: Select):
        return (await session.execute(statement)).scalars().unique().all()

    async def create(self, data_in: dict, session: AsyncSession) -> ModelT:
        db_obj = self.model(**data_in)
        session.add(db_obj)
        await session.commit()
        await session.refresh(db_obj)

        return db_obj

    async def update(
        self,
        db_obj: ModelT,
        data_in: dict,
        session: AsyncSession
    ) -> ModelT:
        for field, value in data_in.items():
            setattr(db_obj, field, value)

        await session.commit()
        await session.refresh(db_obj)

        return db_obj

    async def remove(
        self,
        db_obj: ModelT,
        session: AsyncSession
    ) -> ModelT:
        await session.delete(db_obj)
        await session.commit()

        return db_obj
