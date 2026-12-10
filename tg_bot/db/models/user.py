from enum import StrEnum
from typing import Annotated, List, TYPE_CHECKING

from sqlalchemy import BigInteger, String, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.constants import USER_ENUM_DEFAULT_LENGTH, UserRole
from db.models.base import Base

if TYPE_CHECKING:
    from db.models.order import Order

name_field = Annotated[str, mapped_column(String(32), nullable=False)]


class User(Base):

    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    username: Mapped[name_field] = mapped_column(unique=True)
    first_name: Mapped[name_field]
    last_name: Mapped[name_field]
    role: Mapped[UserRole] = mapped_column(
        Enum(
            UserRole,
            name='user_role',
            native_enum=False,
            length=USER_ENUM_DEFAULT_LENGTH,
            values_callable=lambda roles: [role.value for role in roles],
        ),
        default=UserRole.USER,
        server_default=UserRole.USER,
    )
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
