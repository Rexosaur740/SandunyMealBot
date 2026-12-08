from datetime import date, datetime, timedelta
from typing import Annotated, TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, Integer, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.models import Base

if TYPE_CHECKING:
    from db.models import User

amount_field = Annotated[
    int,
    mapped_column(SmallInteger, nullable=True)
]


class Order(Base):

    user:  Mapped['User'] = relationship(back_populates='orders')
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey('users.id', name='fk_order_relation_user_id_user'),
        nullable=True
    )
    lunch_amount: Mapped[amount_field]
    dinner_amount: Mapped[amount_field]
    order_date: Mapped[date] = mapped_column(
        Date,
        default=(datetime.now() + timedelta(days=1)).date(),
    )
    posted_at: Mapped[date] = mapped_column(
        Date,
        default=datetime.now().date(),
    )

    def __repr__(self):
        _lunch_repr = (
            str(self.lunch_amount) + ' пор\\.' if self.lunch_amount else '\\-'
        )
        _dinner_repr = (
            str(self.dinner_amount) + ' пор\\.'
            if self.dinner_amount else '\\-'
        )
        return (
            f'*{self.order_date.strftime('%d\\.%m')}* \\- '
            f'Обед: {_lunch_repr}, '
            f'Ужин: {_dinner_repr}\n'
        )
