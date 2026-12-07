import re

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import CallbackQueryHandler

from core.dependencies import CustomContext
from crud.order import orders_crud
from handlers import HandlersRouter
from services.keyboard import get_keyboard_with_dates

UPDATE_MESSAGE = (
    'Выберите дату, на которую нужно перенести заявку или что сделать дальше.'
)
CHANGE_MESSAGE = (
    'Выберите что нужно поменять'
)


async def update_order(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    keyboard = get_keyboard_with_dates()

    keyboard[-1] = [
        InlineKeyboardButton(
            'Отменить заявку',
            callback_data='delete_order',
            style='danger'
        ),
        InlineKeyboardButton(
            'Изменить количество порций',
            callback_data='change_order',
            style='success'
        )
    ]
    keyboard.append([
        InlineKeyboardButton(
            'Вернуться',
            callback_data='add_order',
            style='primary'
            )
    ])

    query = update.callback_query
    await query.answer()

    await query.edit_message_text(
        UPDATE_MESSAGE,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    return HandlersRouter.USER_ROUTES


async def change_order(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    query = update.callback_query
    await query.answer()

    keyboard = [
        [
            InlineKeyboardButton(
                'Количество порций обеда',
                callback_data='change_lunch',
                style='success'
            )
        ],
        [
            InlineKeyboardButton(
                'Количество порций ужина',
                callback_data='change_dinner',
                style='danger'
            )
        ],
        [
            InlineKeyboardButton(
                'Вернуться',
                callback_data='add_order',
                style='primary'
            ),
        ]
    ]

    await query.edit_message_text(
        CHANGE_MESSAGE,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    return HandlersRouter.USER_ROUTES


async def change_dinner(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    query = update.callback_query
    await query.answer()

    data = query.data
    amount_match = re.search(r'^change_dinner:(\d)', data)
    order_id = context.user_data['order_id']

    if amount_match:
        new_amount = int(amount_match.group(1))
        update_data = {'dinner_amount': new_amount if new_amount > 0 else None}

        async with context.session_maker() as session:
            order = await orders_crud.get_by_id(id=order_id, session=session)
            await orders_crud.update(
                db_obj=order,
                data_in=update_data,
                session=session
            )

    async with context.session_maker() as session:
        order = await orders_crud.get_by_id(id=order_id, session=session)

        dinner_amount = order.dinner_amount if order.dinner_amount else 0
        order_date = order.order_date.strftime('%d.%m')

    keyboard = [
        [
            InlineKeyboardButton(
                f'{value}' if value > 0 else 'Без ужина',
                callback_data=f'change_dinner:{value}',
                style='primary'
            ) for value in range(0, 4)
        ],
        [
            InlineKeyboardButton(
                'Вернуться',
                callback_data='update_order',
                style='success'
            )
        ]
    ]

    await query.edit_message_text(
        f'Заявка на {order_date}. Текущее количество порций ужина {dinner_amount}.',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    return HandlersRouter.USER_ROUTES


async def change_lunch(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    query = update.callback_query
    await query.answer()

    data = query.data
    amount_match = re.search(r'^change_lunch:(\d)', data)
    order_id = context.user_data['order_id']

    if amount_match:
        new_amount = int(amount_match.group(1))
        update_data = {'lunch_amount': new_amount if new_amount > 0 else None}

        async with context.session_maker() as session:
            order = await orders_crud.get_by_id(id=order_id, session=session)
            await orders_crud.update(
                db_obj=order,
                data_in=update_data,
                session=session
            )

    async with context.session_maker() as session:
        order = await orders_crud.get_by_id(id=order_id, session=session)

        lunch_amount = order.lunch_amount if order.lunch_amount else 0
        order_date = order.order_date.strftime('%d.%m')

    keyboard = [
        [
            InlineKeyboardButton(
                f'{value}' if value > 0 else 'Без обеда',
                callback_data=f'change_lunch:{value}',
                style='primary'
            ) for value in range(0, 4)
        ],
        [
            InlineKeyboardButton(
                'Вернуться',
                callback_data='update_order',
                style='success'
            )
        ]
    ]

    await query.edit_message_text(
        f'Заявка на {order_date}. Текущее количество порций обеда {lunch_amount}.',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    return HandlersRouter.USER_ROUTES


async def remove_order(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    query = update.callback_query
    await query.answer()

    keyboard = [[
        InlineKeyboardButton(
            'Вернуться',
            callback_data='waiting',
            style='success'
        )
    ]]

    order_id = context.user_data.get('order_id')
    if order_id:
        async with context.session_maker() as session:
            order = await orders_crud.get_by_id(id=order_id, session=session)
            deleted_order = await orders_crud.remove(
                db_obj=order,
                session=session
            )
            date = deleted_order.order_date.strftime('%d.%m')

        await query.edit_message_text(
            f'Заявка на {date} был успешно удален',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    else:
        await query.edit_message_text(
            f'Заявка на питание не найдена',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    return HandlersRouter.USER_ROUTES

update_handler = CallbackQueryHandler(
    update_order,
    pattern=r'^update_order$'
)
change_order_handler = CallbackQueryHandler(
    change_order,
    pattern=r'^change_order$'
)
change_dinner_handler = CallbackQueryHandler(
    change_dinner,
    pattern=r'^change_dinner'
)
change_lunch_handler = CallbackQueryHandler(
    change_lunch,
    pattern=r'^change_lunch'
)
remove_order_handler = CallbackQueryHandler(
    remove_order,
    pattern=r'^delete_order$'
)

updating_handlers = [
    update_handler,
    change_dinner_handler,
    change_lunch_handler,
    change_order_handler,
    remove_order_handler
]
