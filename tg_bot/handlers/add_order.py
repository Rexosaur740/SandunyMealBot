import re
import datetime as dt
import logging
from zoneinfo import ZoneInfo

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import CallbackQueryHandler

from core.dependencies import CustomContext
from crud.order import orders_crud
from crud.user import users_crud
from handlers import HandlersRouter
from services.keyboard import (
    get_keyboard_for_current_user,
    get_keyboard_with_dates
)


async def choose_date(
    update: Update,
    context: CustomContext
):
    if context.user_data.get('order_id'):
        context.user_data.pop('order_id')

    keyboard = get_keyboard_with_dates()

    query = update.callback_query
    await query.answer()

    await query.edit_message_text(
        'Выберите даты для заявки',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    return HandlersRouter.USER_ROUTES


async def check_order_date(
    update: Update,
    context: CustomContext
):
    query = update.callback_query
    await query.answer()

    user_id = context.user_data['user_id']

    data: str = query.data
    day, month = [
        int(num) for num in re.search(r'(\d+)\.(\d+)', data).groups()
    ]

    now = dt.datetime.now(tz=ZoneInfo('Asia/Novosibirsk'))
    current_year = (
        now.year + 1 if month == 1 and now.month == 12 else now.year
    )
    order_date = dt.datetime(day=day, month=month, year=current_year).date()

    context.user_data['order_date'] = order_date
    is_empty_queue = not context.user_data.get('order_id')

    async with context.session_maker() as session:
        db_user = await users_crud.get_by_id(id=user_id, session=session)

        order = await orders_crud.get_by_date(
            session=session,
            user=db_user,
            date=order_date
        )
        order_id = order.id if order else None
        if order:
            if is_empty_queue:
                context.user_data['order_id'] = order.id
            lunch_amount = order.lunch_amount
            dinner_amount = order.dinner_amount

    if order_id:
        date = order_date.strftime('%d.%m')
        msg = (
            f'На дату {date} вы уже сделали заявку: \n'
            f'Обед: {str(lunch_amount) + " пор." if lunch_amount else "-"}\n'
            f'Ужин: {str(dinner_amount) + " пор." if dinner_amount else "-"}'
        )
        keyboard = [[
            InlineKeyboardButton(
                'Изменить' if is_empty_queue else 'Вернуться к датам',
                callback_data='update_order',
                style='danger'
            ),
            InlineKeyboardButton(
                'Продолжить',
                callback_data='add_order',
                style='success'
            ),
        ]]
        reply_marker = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(
            msg,
            reply_markup=reply_marker
        )

        return HandlersRouter.USER_ROUTES

    keyboard = [[
        InlineKeyboardButton(
            f'{value}' if value > 0 else 'Без обеда',
            callback_data=f'lunch_{value}',
            style='primary'
        ) for value in range(0, 4)
    ]]
    await query.edit_message_text(
        'Выберите количество порций обеда',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return HandlersRouter.USER_ROUTES


async def get_lunch_amount(
    update: Update,
    context: CustomContext
):
    query = update.callback_query
    await query.answer()
    data = query.data

    lunches = re.search(r'lunch_(\d{1})', data)
    lunch_amount = int(lunches.group(1))
    context.user_data['lunch_amount'] = (
        lunch_amount if lunch_amount > 0 else None
    )

    if context.user_data['lunch_amount']:
        msg = f'Количество порций обеда: {context.user_data['lunch_amount']}. '
    else:
        msg = f'Обед не нужен. '
    keyboard = [[
        InlineKeyboardButton(
            f'{value}' if value > 0 else 'Без ужина',
            callback_data=f'dinner_{value}',
            style='primary'
        ) for value in range(0, 4)
    ]]
    await query.edit_message_text(
        msg + 'А теперь выберите количество пориций ужина',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    return HandlersRouter.USER_ROUTES


async def get_dinner_amount(
    update: Update,
    context: CustomContext
):
    query = update.callback_query
    await query.answer()
    data = query.data

    user_id = context.user_data['user_id']

    dinners = re.search(r'dinner_(\d{1})', data)
    dinner_amount = int(dinners.group(1))
    context.user_data['dinner_amount'] = (
        dinner_amount if dinner_amount > 0 else None
    )

    is_empty_order = (
        context.user_data['lunch_amount'] is None and
        context.user_data['dinner_amount'] is None
    )

    if is_empty_order:
        date_data = context.user_data['order_date'].strftime('%d.%m')
        keyboard = [[
            InlineKeyboardButton(
                'Вернуться',
                callback_data=f'{date_data}',
                style='primary'
            )
        ]]

        await query.edit_message_text(
            f'Нельзя оставить пустую заявку',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

        return HandlersRouter.USER_ROUTES

    order_dict = {
        field: value for field, value in context.user_data.items()
        if field in ('order_date', 'lunch_amount', 'dinner_amount')
    }

    if order_id := context.user_data.get('order_id'):
        async with context.session_maker() as session:
            db_user = await users_crud.get_by_id(id=user_id, session=session)
            order_dict.update({
                'user_id': user_id,
                'user': db_user
            })

            order = await orders_crud.get_by_id(order_id, session)
            await orders_crud.update(
                db_obj=order,
                data_in=order_dict,
                session=session
            )

        keyboard = await get_keyboard_for_current_user(
            user_id=user_id,
            context=context
        )
        await query.edit_message_text(
            f'Заявка успешно обновлена',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

        context.user_data.pop('order_id')
        return HandlersRouter.USER_ROUTES

    async with context.session_maker() as session:
        db_user = await users_crud.get_by_id(id=user_id, session=session)
        order_dict.update({
            'user_id': user_id,
            'user': db_user
        })

        order = await orders_crud.create(
            data_in=order_dict,
            session=session
        )

    date = order_dict['order_date'].strftime('%d.%m')
    keyboard = get_keyboard_with_dates()

    await query.edit_message_text(
        f'Заявка на {date} успешно создана',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    return HandlersRouter.USER_ROUTES


choose_date_handler = CallbackQueryHandler(
    choose_date,
    pattern=r'^add_order$'
)
check_date_handler = CallbackQueryHandler(
    check_order_date,
    pattern=r'^\d+\.\d+$'
)
lunch_amount_handler = CallbackQueryHandler(
    get_lunch_amount,
    pattern=r'^lunch_\d$'
)
dinner_amount_handler = CallbackQueryHandler(
    get_dinner_amount,
    pattern=r'^dinner_\d$'
)

add_order_handlers = [
    choose_date_handler,
    check_date_handler,
    lunch_amount_handler,
    dinner_amount_handler
]
