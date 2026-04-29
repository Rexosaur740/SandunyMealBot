import enum
from datetime import date
from typing import List

from sqlalchemy import Enum, Date, ForeignKey, SmallInteger, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class UserRole(enum.Enum):
    ADMIN = 'admin'
    CHEF = 'chef'
    USER = 'user'


class User(Base):
    __tablename__ = 'user_table'
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(32))
    first_name: Mapped[str] = mapped_column(String(32))
    last_name: Mapped[str] = mapped_column(String(32))
    role: Mapped[str] = mapped_column(Enum(UserRole), default=UserRole.USER)
    orders: Mapped[List['Order'] | None] = relationship(back_populates='user')

    def __repr__(self):
        return f'Сотрудник {self.last_name} {self.first_name}. \
            Ник в tg: {self.username}.'


class Order(Base):
    __tablename__ = 'order_table'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('user_table.id'))
    user: Mapped['User'] = relationship(back_populates='order')
    lunch_amount: Mapped[int] = mapped_column(SmallInteger)
    dinner_amount: Mapped[int] = mapped_column(SmallInteger)
    order_date: Mapped[date] = mapped_column(Date)

    def __repr__(self):
        return f'Заказ на {self.order_date} \
        на имя {self.user.last_name} {self.user.first_name} - \
        кол-во обедов: {self.lunch_amount}, \
        кол-во ужинов: {self.dinner_amount}'
