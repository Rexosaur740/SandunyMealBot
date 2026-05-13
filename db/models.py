import enum
from datetime import date, timedelta, datetime
from typing import Annotated, List

from sqlalchemy import BigInteger, func, ForeignKey, SmallInteger, String
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


name_field = Annotated[str, mapped_column(String(32), nullable=False)]
amout_field = Annotated[int, mapped_column(SmallInteger, default=1)]


class Base(AsyncAttrs, DeclarativeBase):
    __abstract__ = True


class UserRole(str, enum.Enum):
    ADMIN = 'admin'
    CHEF = 'chef'
    USER = 'user'


class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    username: Mapped[name_field] = mapped_column(unique=True)
    first_name: Mapped[name_field]
    last_name: Mapped[name_field]
    role: Mapped[UserRole] = mapped_column(default=UserRole.USER)
    orders: Mapped[List['Order'] | None] = relationship(
        'Order',
        back_populates='user',
        cascade="all, delete-orphan",
        lazy='joined'
    )

    def __repr__(self):
        return f'Сотрудник {self.last_name} {self.first_name}. \
            Ник в tg: {self.username}.'


class Order(Base):
    __tablename__ = 'orders'
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    user: Mapped['User'] = relationship('User', back_populates='orders')
    lunch_amount: Mapped[amout_field]
    dinner_amount: Mapped[amout_field]
    order_date: Mapped[date] = mapped_column(
        default=(datetime.now() + timedelta(days=1)).date(),
        server_default=func.now()
    )
    posted_at: Mapped[date] = mapped_column(
        default=datetime.now(),
        server_default=func.now()
    )

    def __repr__(self):
        return (f'Заказ на {self.order_date} '
        f'на имя {self.user.last_name} {self.user.first_name} - '
        f'кол-во обедов: {self.lunch_amount}, '
        f'кол-во ужинов: {self.dinner_amount}')
