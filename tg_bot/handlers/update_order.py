import re

from loguru import logger
from sqlalchemy.exc import SQLAlchemyError
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import CallbackQueryHandler

from core.constants import (
    ADD_ORDER_CALLBACK,
    DATE_STR_FORMAT,
    GET_BACK_MESSAGE,
    UPDATE_ORDER_CALLBACK,
    WAITING_CALLBACK
)
from core.dependencies import CustomContext
from core.logging import set_log_user
from crud.order import orders_crud
from handlers import HandlersRouter
from services.exceptions import exception_message_handler
from services.keyboard import get_keyboard_with_dates

DELETE_BUTTON_CALLBACK = 'delete_order'
CHANGE_BUTTON_CALLBACK = 'change_order'
CHANGE_LUNCH_BUTTON_CALLBACK = 'change_lunch'
CHANGE_DINNER_BUTTON_CALLBACK = 'change_dinner'
DINNER_FORMATABLE_CALLBACK = CHANGE_DINNER_BUTTON_CALLBACK + ':{value}'
LUNCH_FORMATABLE_CALLBACK = CHANGE_LUNCH_BUTTON_CALLBACK + ':{value}'
EMPTY_DINNER_BUTTON_TEXT = 'Без ужина'
EMPTY_LUNCH_BUTTON_TEXT = 'Без обеда'

UPDATE_ORDER_PATTERN = r'^update_order$'
CHANGE_ORDER_PATTERN = r'^change_order$'
DELETE_ORDER_PATTERN = r'^delete_order$'
DINNER_CALLBACK_PATTERN = r'^change_dinner:(\d)'
LUNCH_CALLBACK_PATTERN = r'^change_lunch:(\d)'

DELETE_BUTTON_TEXT = 'Отменить заявку'
CHANGE_BUTTON_TEXT = 'Изменить количество порций'
CHANGE_LUNCH_BUTTON_TEXT = 'Количество порций обеда'
CHANGE_DINNER_BUTTON_TEXT = 'Количество порций ужина'

UPDATE_MESSAGE = (
    'Выберите дату, на которую нужно перенести заявку или что сделать дальше.'
)
CHANGE_MESSAGE = (
    'Выберите что нужно поменять'
)
MESSAGE_WITH_DINNER_AMOUNT = (
    'Заявка на {order_date}. Текущее количество порций ужина: {dinner_amount}.'
)
MESSAGE_WITH_LUNCH_AMOUNT = (
    'Заявка на {order_date}. Текущее количество порций обеда: {lunch_amount}.'
)
SUCCESSFULL_ORDER_DELETE_MESSAGE = 'Заявка на {date} была успешно удалена'
ORDER_NOT_FOUND_MESSAGE = 'Заявка на питание не найдена'

USER_PERFORM_UPDATE_ACTION_LOG = 'User perform order update'
USER_CHANGING_HIS_ORDER_LOG = 'User choosing item to update in order'
USER_CHANGING_DINNER_AMOUNT_LOG = 'User picking new amount of dinner portions'
USER_ENTERS_DINNER_AMOUNT_LOG = 'User picked new amount of dinner portions'
USER_CHANGING_LUNCH_AMOUNT_LOG = 'User picking new amount of lunch portions'
USER_ENTERS_LUNCH_AMOUNT_LOG = 'User picked new amount of lunch portions'
SUCCESSFULL_ORDER_UPDATE_LOG = 'Order was successfully updated'
USER_REMOVING_ORDER_LOG = 'User perform removing order action'
ORDER_FOUND_LOG = 'Found order with id: {order_id}'
SUCCESSFULL_ORDER_DELETE_LOG = (
    'Order with id: {order_id} was successfully deleted'
)
ORDER_NOT_FOUND_LOG = 'Order with id: {order_id} not found'


async def update_order(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    set_log_user(username=context.user_data.get('username'))
    logger.info(USER_PERFORM_UPDATE_ACTION_LOG)

    keyboard = get_keyboard_with_dates()

    keyboard[-1] = [
        InlineKeyboardButton(
            text=DELETE_BUTTON_TEXT,
            callback_data=DELETE_BUTTON_CALLBACK,
            style='danger'
        ),
        InlineKeyboardButton(
            text=CHANGE_BUTTON_TEXT,
            callback_data=CHANGE_BUTTON_CALLBACK,
            style='success'
        )
    ]
    keyboard.append([
        InlineKeyboardButton(
            text=GET_BACK_MESSAGE,
            callback_data=ADD_ORDER_CALLBACK,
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
    set_log_user(username=context.user_data.get('username'))
    logger.info(USER_CHANGING_HIS_ORDER_LOG)

    query = update.callback_query
    await query.answer()

    keyboard = [
        [
            InlineKeyboardButton(
                text=CHANGE_LUNCH_BUTTON_TEXT,
                callback_data=CHANGE_LUNCH_BUTTON_CALLBACK,
                style='success'
            )
        ],
        [
            InlineKeyboardButton(
                text=CHANGE_DINNER_BUTTON_TEXT,
                callback_data=CHANGE_DINNER_BUTTON_CALLBACK,
                style='danger'
            )
        ],
        [
            InlineKeyboardButton(
                GET_BACK_MESSAGE,
                callback_data=ADD_ORDER_CALLBACK,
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
    set_log_user(username=context.user_data.get('username'))
    logger.info(USER_CHANGING_DINNER_AMOUNT_LOG)

    query = update.callback_query
    await query.answer()

    data = query.data
    amount_match = re.search(DINNER_CALLBACK_PATTERN, data)
    order_id = context.user_data['order_id']

    try:
        if amount_match:
            logger.info(USER_ENTERS_DINNER_AMOUNT_LOG)
            new_amount = int(amount_match.group(1))
            update_data = {
                'dinner_amount': new_amount if new_amount > 0 else None
            }

            async with context.session_maker() as session:
                order = await orders_crud.get_by_id(
                    id=order_id,
                    session=session
                )
                await orders_crud.update(
                    db_obj=order,
                    data_in=update_data,
                    session=session
                )

            logger.info(SUCCESSFULL_ORDER_UPDATE_LOG)

        async with context.session_maker() as session:
            order = await orders_crud.get_by_id(id=order_id, session=session)

            dinner_amount = order.dinner_amount if order.dinner_amount else 0
            order_date = order.order_date.strftime(DATE_STR_FORMAT)

    except SQLAlchemyError:
        await exception_message_handler(query=query)
        raise

    keyboard = [
        [
            InlineKeyboardButton(
                text=f'{value}' if value > 0 else EMPTY_DINNER_BUTTON_TEXT,
                callback_data=DINNER_FORMATABLE_CALLBACK.format(value=value),
                style='primary'
            ) for value in range(0, 4)
        ],
        [
            InlineKeyboardButton(
                text=GET_BACK_MESSAGE,
                callback_data=UPDATE_ORDER_CALLBACK,
                style='success'
            )
        ]
    ]

    await query.edit_message_text(
        text=MESSAGE_WITH_DINNER_AMOUNT.format(
            order_date=order_date,
            dinner_amount=dinner_amount
        ),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    return HandlersRouter.USER_ROUTES


async def change_lunch(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    set_log_user(username=context.user_data.get('username'))
    logger.info(USER_CHANGING_LUNCH_AMOUNT_LOG)

    query = update.callback_query
    await query.answer()

    data = query.data
    amount_match = re.search(LUNCH_CALLBACK_PATTERN, data)
    order_id = context.user_data['order_id']

    try:
        if amount_match:
            logger.info(USER_ENTERS_LUNCH_AMOUNT_LOG)
            new_amount = int(amount_match.group(1))
            update_data = {
                'lunch_amount': new_amount if new_amount > 0 else None
            }

            async with context.session_maker() as session:
                order = await orders_crud.get_by_id(
                    id=order_id,
                    session=session
                )
                await orders_crud.update(
                    db_obj=order,
                    data_in=update_data,
                    session=session
                )

            logger.info(SUCCESSFULL_ORDER_UPDATE_LOG)

        async with context.session_maker() as session:
            order = await orders_crud.get_by_id(id=order_id, session=session)

            lunch_amount = order.lunch_amount if order.lunch_amount else 0
            order_date = order.order_date.strftime(DATE_STR_FORMAT)
    except SQLAlchemyError:
        await exception_message_handler(query=query)
        raise

    keyboard = [
        [
            InlineKeyboardButton(
                f'{value}' if value > 0 else EMPTY_LUNCH_BUTTON_TEXT,
                callback_data=LUNCH_FORMATABLE_CALLBACK.format(value=value),
                style='primary'
            ) for value in range(0, 4)
        ],
        [
            InlineKeyboardButton(
                GET_BACK_MESSAGE,
                callback_data=UPDATE_ORDER_CALLBACK,
                style='success'
            )
        ]
    ]

    await query.edit_message_text(
        text=MESSAGE_WITH_LUNCH_AMOUNT.format(
            order_date=order_date,
            lunch_amount=lunch_amount
        ),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    return HandlersRouter.USER_ROUTES


async def remove_order(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    set_log_user(username=context.user_data.get('username'))
    logger.info(USER_REMOVING_ORDER_LOG)

    query = update.callback_query
    await query.answer()

    keyboard = [[
        InlineKeyboardButton(
            text=GET_BACK_MESSAGE,
            callback_data=WAITING_CALLBACK,
            style='success'
        )
    ]]

    order_id = context.user_data.get('order_id')
    if order_id:
        logger.info(ORDER_FOUND_LOG.format(order_id=order_id))
        try:
            async with context.session_maker() as session:
                order = await orders_crud.get_by_id(
                    id=order_id,
                    session=session
                )
                deleted_order = await orders_crud.remove(
                    db_obj=order,
                    session=session
                )
                date = deleted_order.order_date.strftime(DATE_STR_FORMAT)
        except SQLAlchemyError:
            await exception_message_handler(query=query)
            raise

        context.user_data.pop('order_id')

        logger.info(SUCCESSFULL_ORDER_DELETE_LOG.format(order_id=order_id))

        await query.edit_message_text(
            text=SUCCESSFULL_ORDER_DELETE_MESSAGE.format(date=date),
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    else:
        logger.warning(ORDER_NOT_FOUND_LOG.format(order_id=order_id))
        await query.edit_message_text(
            text=ORDER_NOT_FOUND_MESSAGE,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    return HandlersRouter.USER_ROUTES

update_handler = CallbackQueryHandler(
    update_order,
    pattern=UPDATE_ORDER_PATTERN
)
change_order_handler = CallbackQueryHandler(
    change_order,
    pattern=CHANGE_ORDER_PATTERN
)
change_dinner_handler = CallbackQueryHandler(
    change_dinner,
    pattern=DINNER_CALLBACK_PATTERN
)
change_lunch_handler = CallbackQueryHandler(
    change_lunch,
    pattern=LUNCH_CALLBACK_PATTERN
)
remove_order_handler = CallbackQueryHandler(
    remove_order,
    pattern=DELETE_ORDER_PATTERN
)

updating_handlers = [
    update_handler,
    change_dinner_handler,
    change_lunch_handler,
    change_order_handler,
    remove_order_handler
]
