import re
import datetime as dt
from zoneinfo import ZoneInfo

from loguru import logger
from sqlalchemy.exc import SQLAlchemyError
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import CallbackQueryHandler

import core.constants as const
from core.config import settings
from core.dependencies import CustomContext
from core.logging import set_log_user
from crud.order import orders_crud
from crud.user import users_crud
from handlers import HandlersRouter
from services.exceptions import exception_message_handler
from services.keyboard import (
    get_keyboard_for_current_user,
    get_keyboard_with_dates
)

USER_STARTING_ORDER_SEQUENCE_LOG = (
    'User launched order sequence. Choosing date'
)
USER_GET_EXISTING_ORDER_LOG = (
    'User gets existing order on {date}'
)
USER_CHOOSE_LUNCH_AMOUNT_LOG = 'User choosing lunch amount.'
USER_CHOOSE_DINNER_AMOUNT_LOG = 'User choosing dinner amount'
USER_SUCCESFULL_ORDER_CREATE_LOG = (
    'User successfully created a new order on {date}'
)
USER_SUCCESFULL_ORDER_UPDATE_LOG = (
    'User successfully updated his order on {date}'
)

CHOOSE_DATE_MESSAGE = 'Выберите даты для заявки'
CHOOSE_LUNCH_AMOUNT_MESSAGE = 'Выберите количество порций обеда.'
EXISTING_ORDER_MESSAGE = (
    'На дату {date} вы уже сделали заявку: \n'
    'Обед: {lunch}\n'
    'Ужин: {dinner}'
)
LUNCH_ANSWER_MESSAGE = 'Количество порций обеда: {lunch}. '
NONE_LUNCH_ANSWER_MESSAGE = 'Обед не нужен. '
CHOOSE_DINNER_AMOUNT_MESSAGE = 'А теперь выберите количество пориций ужина'
EMPTY_ORDER_ERROR_MESSAGE = 'Нельзя оставить пустую заявку'
SUCCESSFULL_ORDER_UPDATE_MESSAGE = 'Заявка успешно обновлена'
SUCCESSFULL_ORDER_CREATE_MESSAGE = 'Заявка на {date} успешно создана'
EMPTY_LUNCH_TEXT = 'Без обеда'
EMPTY_DINNER_TEXT = 'Без ужина'

CHANGE_ORDER_BUTTON = 'Изменить'
RETURN_BUTTON = 'Вернуться к датам'

LUNCH_AMOUNT_CALLBACK = 'lunch_{value}'
DINNER_AMOUNT_CALLBACK = 'dinner_{value}'
LUNCH_CALLBACK_PATTERN = r'^lunch_(\d{1})$'
DINNER_CALLBACK_PATTERN = r'^dinner_(\d{1})$'
ADD_ORDER_CALLBACK_PATTERN = r'^add_order$'
CHOOSE_DATE_CALLBACK_PATTERN = r'^\d{2}\.\d{2}$'

ORDER_ACCESSIBLE_FIELDS = frozenset({
    'order_date',
    'lunch_amount',
    'dinner_amount'
})


async def choose_date(
    update: Update,
    context: CustomContext
):
    set_log_user(username=context.user_data.get('username'))

    if context.user_data.get('order_id'):
        context.user_data.pop('order_id')

    keyboard = get_keyboard_with_dates()

    query = update.callback_query
    await query.answer()

    logger.info(USER_STARTING_ORDER_SEQUENCE_LOG.format(
        username=context.user_data['username']
    ))

    await query.edit_message_text(
        CHOOSE_DATE_MESSAGE,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    return HandlersRouter.USER_ROUTES


async def check_order_date(
    update: Update,
    context: CustomContext
):
    set_log_user(username=context.user_data.get('username'))
    query = update.callback_query
    await query.answer()

    user_id = context.user_data['user_id']

    data: str = query.data
    day, month = [
        int(num) for num in re.search(r'(\d+)\.(\d+)', data).groups()
    ]

    now = dt.datetime.now(tz=ZoneInfo(settings.LOCAL_TIMEZONE))
    current_year = (
        now.year + 1 if month == 1 and now.month == 12 else now.year
    )
    order_date = dt.datetime(day=day, month=month, year=current_year).date()

    context.user_data['order_date'] = order_date
    is_empty_queue = not context.user_data.get('order_id')

    try:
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
    except SQLAlchemyError:
        await exception_message_handler(query=query)
        raise

    if order_id:
        date = order_date.strftime('%d.%m')
        logger.info(USER_GET_EXISTING_ORDER_LOG.format(
            username=context.user_data['username'],
            date=date
        ))

        str_lunch_amount = str(lunch_amount) + ' пор.' if lunch_amount else '-'
        str_dinner_amount = (
            str(dinner_amount) + ' пор.' if dinner_amount else '-'
        )
        keyboard = [[
            InlineKeyboardButton(
                CHANGE_ORDER_BUTTON if is_empty_queue else RETURN_BUTTON,
                callback_data=const.UPDATE_ORDER_CALLBACK,
                style='danger'
            ),
            InlineKeyboardButton(
                const.CONTINUE_MESSAGE,
                callback_data=const.ADD_ORDER_CALLBACK,
                style='success'
            ),
        ]]
        reply_marker = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(
            EXISTING_ORDER_MESSAGE.format(
                date=date,
                lunch=str_lunch_amount,
                dinner=str_dinner_amount
            ),
            reply_markup=reply_marker
        )

        return HandlersRouter.USER_ROUTES

    logger.info(USER_CHOOSE_LUNCH_AMOUNT_LOG.format(
        username=context.user_data['username']
    ))
    keyboard = [[
        InlineKeyboardButton(
            f'{value}' if value > 0 else EMPTY_LUNCH_TEXT,
            callback_data=LUNCH_AMOUNT_CALLBACK.format(value=value),
            style='primary'
        ) for value in range(0, 4)
    ]]
    await query.edit_message_text(
        CHOOSE_LUNCH_AMOUNT_MESSAGE,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return HandlersRouter.USER_ROUTES


async def get_lunch_amount(
    update: Update,
    context: CustomContext
):
    set_log_user(username=context.user_data.get('username'))
    logger.info(USER_CHOOSE_DINNER_AMOUNT_LOG.format(
            username=context.user_data['username']
    ))
    query = update.callback_query
    await query.answer()
    data = query.data

    lunches = re.search(LUNCH_CALLBACK_PATTERN, data)
    lunch_amount = int(lunches.group(1))
    context.user_data['lunch_amount'] = (
        lunch_amount if lunch_amount > 0 else None
    )

    msg = (
        LUNCH_ANSWER_MESSAGE if context.user_data['lunch_amount']
        else NONE_LUNCH_ANSWER_MESSAGE
    ) + CHOOSE_DINNER_AMOUNT_MESSAGE
    keyboard = [[
        InlineKeyboardButton(
            f'{value}' if value > 0 else EMPTY_DINNER_TEXT,
            callback_data=DINNER_AMOUNT_CALLBACK.format(value=value),
            style='primary'
        ) for value in range(0, 4)
    ]]
    await query.edit_message_text(
        msg,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    return HandlersRouter.USER_ROUTES


async def get_dinner_amount(
    update: Update,
    context: CustomContext
):
    set_log_user(username=context.user_data.get('username'))
    query = update.callback_query
    await query.answer()
    data = query.data

    user_id = context.user_data['user_id']

    dinners = re.search(DINNER_CALLBACK_PATTERN, data)
    dinner_amount = int(dinners.group(1))
    context.user_data['dinner_amount'] = (
        dinner_amount if dinner_amount > 0 else None
    )

    is_empty_order = (
        context.user_data.get('lunch_amount') is None and
        context.user_data.get('dinner_amount') is None
    )

    if is_empty_order:
        date_data = context.user_data['order_date'].strftime('%d.%m')
        keyboard = [[
            InlineKeyboardButton(
                const.GET_BACK_MESSAGE,
                callback_data=const.DATE_CALLBACK.format(date=date_data),
                style='primary'
            )
        ]]

        await query.edit_message_text(
            EMPTY_ORDER_ERROR_MESSAGE,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

        return HandlersRouter.USER_ROUTES

    order_dict = {
        field: value for field, value in context.user_data.items()
        if field in ORDER_ACCESSIBLE_FIELDS
    }

    if order_id := context.user_data.get('order_id'):
        try:
            async with context.session_maker() as session:
                db_user = await users_crud.get_by_id(
                    id=user_id,
                    session=session
                )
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
        except SQLAlchemyError:
            await exception_message_handler(query=query)
            raise

        keyboard = await get_keyboard_for_current_user(
            user_id=user_id,
            context=context
        )
        await query.edit_message_text(
            SUCCESSFULL_ORDER_UPDATE_MESSAGE,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        logger.info(USER_SUCCESFULL_ORDER_UPDATE_LOG.format(date=date_data))

        context.user_data.pop('order_id')
        return HandlersRouter.USER_ROUTES

    try:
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
    except SQLAlchemyError:
        await exception_message_handler(query=query)
        raise

    date = order_dict['order_date'].strftime('%d.%m')
    keyboard = get_keyboard_with_dates()

    await query.edit_message_text(
        SUCCESSFULL_ORDER_CREATE_MESSAGE.format(date=date),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    logger.info(USER_SUCCESFULL_ORDER_CREATE_LOG.format(date=date))

    return HandlersRouter.USER_ROUTES


choose_date_handler = CallbackQueryHandler(
    choose_date,
    pattern=ADD_ORDER_CALLBACK_PATTERN
)
check_date_handler = CallbackQueryHandler(
    check_order_date,
    pattern=CHOOSE_DATE_CALLBACK_PATTERN
)
lunch_amount_handler = CallbackQueryHandler(
    get_lunch_amount,
    pattern=LUNCH_CALLBACK_PATTERN
)
dinner_amount_handler = CallbackQueryHandler(
    get_dinner_amount,
    pattern=DINNER_CALLBACK_PATTERN
)

add_order_handlers = [
    choose_date_handler,
    check_date_handler,
    lunch_amount_handler,
    dinner_amount_handler
]
