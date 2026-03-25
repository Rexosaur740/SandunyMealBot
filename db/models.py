from datetime import datetime
from typing import List

from sqlalchemy import ForeignKey
from sqlalchemy import DateTime, SmallInteger, String
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = 'user_table'
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(32))
    first_name: Mapped[str] = mapped_column(String(32))
    last_name: Mapped[str] = mapped_column(String(32))
    orders: Mapped[List['Order']] = relationship()

    def __repr__(self):
        return f'Сотрудник {self.last_name} {self.first_name}. \
            Ник в tg: {self.username}.'


class Order(Base):
    __tablename__ = 'order_table'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('user_table.id'))
    lunch_amount: Mapped[int] = mapped_column(SmallInteger)
    dinner_amount: Mapped[int] = mapped_column(SmallInteger)
    order_date: Mapped[datetime] = mapped_column(DateTime)

    # def __repr__(self):
    #     return f'Заказ на {self.order_date}\
    #     на имя {self.User.last_name} {self.User.first_name} - \
    #     кол-во обедов: {self.lunch_amount}, \
    #     кол-во ужинов: {self.dinner_amount}'
