import datetime as dt
import re
from zoneinfo import ZoneInfo

from loguru import logger
from sqlalchemy.exc import SQLAlchemyError
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import CallbackQueryHandler

from core.config import settings
from core.constants import CONTINUE_MESSAGE, DATE_STR_FORMAT, WAITING_CALLBACK
from core.dependencies import CustomContext
from core.logging import set_log_user
from crud.order import orders_crud
from handlers import HandlersRouter
from services.exceptions import exception_message_handler
from services.keyboard import get_keyboard_with_dates

BUTTON_PATTERN = 'orders_on'
CHOOSE_CALLBACK = 'day_orders'

CHOOSE_PATTERN = r'^day_orders$'
DATE_PATTERN = r'^orders_on_(?P<day>\d{2})\.(?P<month>\d{2})$'

CHOOSE_DATE_MESSAGE = 'Выберите нужную дату'
MESSAGE_BEGINNING = 'Количество заявок на *{day}\\.{month}*:\n'
TOTAL_MESSAGE = (
    '\n*Обед* \\- {total_lunch} пор\\.\n*Ужин* \\- {total_dinner} пор\\.'
)
CHOOSE_OTHER_DATE_MESSAGE = 'Выбрать другую дату'

USER_CHOOSING_DATE_FOR_REPORT_LOG = 'User choosing date for orders report'
USER_GET_ORDER_REPORT_LOG = 'User getting report for choosen date'
SUCCESSFULL_REPORT_SENDING_LOG = (
    'Orders report for {date} was successfully sended'
)


async def choose_date_for_orders(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    set_log_user(username=context.user_data.get('username'))
    logger.info(USER_CHOOSING_DATE_FOR_REPORT_LOG)

    query = update.callback_query
    await query.answer()

    keyboard = get_keyboard_with_dates(additional_data=BUTTON_PATTERN)

    await query.edit_message_text(
        CHOOSE_DATE_MESSAGE,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    return HandlersRouter.USER_ROUTES


async def get_orders_by_date(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    set_log_user(username=context.user_data.get('username'))
    logger.info(USER_GET_ORDER_REPORT_LOG)

    query = update.callback_query
    await query.answer()

    data = query.data
    date_match: re.Match = re.search(DATE_PATTERN, data)
    day, month = [
        int(num) for num in date_match.groups()
    ]

    now = dt.datetime.now(tz=ZoneInfo(settings.LOCAL_TIMEZONE))
    current_year = (
        now.year + 1 if month == 1 and now.month == 12 else now.year
    )
    orders_date = dt.datetime(day=day, month=month, year=current_year).date()

    total_dinner = 0
    total_lunch = 0
    try:
        async with context.session_maker() as session:
            orders = await orders_crud.get_multi_by_date(
                date=orders_date,
                session=session
            )
            for row in orders:
                total_lunch += row.lunch_amount if row.lunch_amount else 0
                total_dinner += row.dinner_amount if row.dinner_amount else 0
    except SQLAlchemyError:
        await exception_message_handler(query=query)
        raise

    message = (
        MESSAGE_BEGINNING.format(day=day, month=month) +
        TOTAL_MESSAGE.format(
            total_lunch=total_lunch,
            total_dinner=total_dinner
        )
    )
    keyboard = [[
        InlineKeyboardButton(
            CHOOSE_OTHER_DATE_MESSAGE,
            callback_data=CHOOSE_CALLBACK,
            style='primary'
        ),
        InlineKeyboardButton(
            CONTINUE_MESSAGE,
            callback_data=WAITING_CALLBACK,
            style='success'
        )
    ]]

    await query.edit_message_text(
        message,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.MARKDOWN_V2
    )
    logger.info(SUCCESSFULL_REPORT_SENDING_LOG.format(
        date=orders_date.strftime(DATE_STR_FORMAT)
    ))

    return HandlersRouter.USER_ROUTES


date_handler = CallbackQueryHandler(
    choose_date_for_orders,
    pattern=CHOOSE_PATTERN
)
day_orders_handler = CallbackQueryHandler(
    get_orders_by_date,
    pattern=DATE_PATTERN
)

day_orders_handlers = [
    date_handler,
    day_orders_handler
]
