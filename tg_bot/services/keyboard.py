from datetime import datetime, time, timedelta
from typing import Sequence
from zoneinfo import ZoneInfo

from telegram import InlineKeyboardButton

from core.dependencies import CustomContext
from crud.user import users_crud
from db.models.user import UserRole


async def get_keyboard_for_current_user(
    user_id: int,
    context: CustomContext,
    query_data: str | None = None
) -> Sequence[Sequence[InlineKeyboardButton]]:
    async with context.session_maker() as session:
        db_user = await users_crud.get_by_id(id=user_id, session=session)
        user_role = db_user.role

    keyboard = [
        [
            InlineKeyboardButton(
                text='Мои заявки питания',
                callback_data='my_orders',
                style='primary'
            ),
            InlineKeyboardButton(
                'Сделать заявку',
                callback_data='add_order',
                style='success'
            )
        ],
    ]

    if user_role == UserRole.CHEF:
        keyboard.append([
            InlineKeyboardButton(
                'Показать заявки на день',
                callback_data='day_orders'
            )
        ])

    if user_role == UserRole.ADMIN:
        keyboard.append(
            [
                InlineKeyboardButton(
                    'Сменить роль пользователю',
                    callback_data='change_role'
                )
            ]
        )
        keyboard.append(
            [
                InlineKeyboardButton(
                    'Сформировать таблицу заявок на сегодня',
                    callback_data='get_excel'
                )
            ]
        )

    if query_data == 'my_orders':
        keyboard[0][0] = InlineKeyboardButton(
            'Вернуться',
            callback_data='waiting',
            style='primary'
        )

    return keyboard


def get_keyboard_with_dates(
    additional_data: str | None = None
) -> list[list[InlineKeyboardButton | None]]:
    today = datetime.now(tz=ZoneInfo('Asia/Novosibirsk'))
    midday = time(12, 0, 0)
    start_number = 1 if additional_data is None else 0
    keyboard_rows: list[list[InlineKeyboardButton | None]] = [[], []]

    if today.time() >= midday and additional_data is None:
        start_number += 1

    for day in range(start_number, (start_number + 6)):
        td = timedelta(days=day)
        button = datetime.strftime(today + td, '%d.%m')
        button_message = button
        if additional_data:
            button = f'{additional_data}_{button}'
        keyboard_rows[(day - start_number) // 3].append(
            InlineKeyboardButton(
                button_message,
                callback_data=button,
                style='primary'
            )
        )

    keyboard = keyboard_rows
    keyboard.append(
        [
            InlineKeyboardButton(
                'Продолжить',
                callback_data='waiting',
                style='success'
            )
        ]
    )

    return keyboard
