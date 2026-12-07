from sqlalchemy import select

from crud.base import CRUDBase
from db.models import User


class UserCRUD(CRUDBase):
    async def get_by_tg_id(self, tg_id, session) -> User:
        statement = select(self.model).where(self.model.telegram_id == tg_id)
        return await super().get(session=session, statement=statement)


users_crud = UserCRUD(User)
