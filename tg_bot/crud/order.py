import datetime as dt
from typing import Sequence

from sqlalchemy import Row, select
from sqlalchemy.ext.asyncio import AsyncSession

from crud.base import CRUDBase
from db.models import Order, User


class OrderCRUD(CRUDBase):
    async def get_multi_by_date(
        self,
        date: dt.date,
        session: AsyncSession
    ) -> Sequence[Row]:
        statement = select(
            User.first_name,
            User.last_name,
            self.model.lunch_amount,
            self.model.dinner_amount
        ).join(User, self.model.user_id == User.id).where(
            Order.order_date == date
        ).order_by(User.last_name)

        return (await session.execute(statement)).all()

    async def get_user_orders(
        self,
        session: AsyncSession,
        user: User,
        date: dt.date | None = dt.datetime.now().date()
    ) -> Sequence[Order]:
        statement = select(self.model).where(
            self.model.user == user,
            self.model.order_date >= date
        ).order_by(self.model.order_date)

        return await super().get_multi(session=session, statement=statement)

    async def get_by_date(
        self,
        session: AsyncSession,
        user: User,
        date: dt.date
    ) -> Order:
        statement = select(self.model).where(
            self.model.user == user,
            self.model.order_date == date
        )
        return await super().get(session=session, statement=statement)


orders_crud = OrderCRUD(Order)
