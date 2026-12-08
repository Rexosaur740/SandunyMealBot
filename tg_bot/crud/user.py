from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from crud.base import CRUDBase
from db.models import User


class UserCRUD(CRUDBase):
    async def get_by_tg_id(self, tg_id: int, session: AsyncSession) -> User:
        statement = select(self.model).where(self.model.telegram_id == tg_id)
        return await super().get(session=session, statement=statement)

    async def get_by_username(
        self,
        username: str,
        session: AsyncSession
    ) -> User:
        statement = select(self.model).where(self.model.username == username)
        return await super().get(session=session, statement=statement)


users_crud = UserCRUD(User)
