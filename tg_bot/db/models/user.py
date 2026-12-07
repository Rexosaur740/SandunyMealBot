from enum import StrEnum
from typing import Annotated, List, TYPE_CHECKING

from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.models.base import Base

if TYPE_CHECKING:
    from db.models.order import Order

name_field = Annotated[str, mapped_column(String(32), nullable=False)]


class UserRole(StrEnum):
    ADMIN = 'admin'
    CHEF = 'chef'
    USER = 'user'


class User(Base):

    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    username: Mapped[name_field] = mapped_column(unique=True)
    first_name: Mapped[name_field]
    last_name: Mapped[name_field]
    role: Mapped[UserRole] = mapped_column(String, default=UserRole.USER)
    orders: Mapped[List['Order'] | None] = relationship(
        back_populates='user',
        cascade="all, delete-orphan",
        lazy='joined',
    )

    def __repr__(self):
        return (
            f'Сотрудник {self.last_name} {self.first_name}. ' +
            f'Ник в tg: {self.username}.'
        )
