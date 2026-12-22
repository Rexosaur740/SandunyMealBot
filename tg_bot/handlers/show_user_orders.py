from loguru import logger
from sqlalchemy.exc import SQLAlchemyError
from telegram import InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import CallbackQueryHandler

from core.dependencies import CustomContext
from core.logging import set_log_user
from crud.order import orders_crud
from crud.user import users_crud
from handlers import HandlersRouter
from services.exceptions import exception_message_handler
from services.keyboard import get_keyboard_for_current_user

MY_ORDERS_CALLBACK_PATTERN = r'^my_orders$'

USER_REQUESTING_HIS_ORDERS_LOG = 'User requested his orders'
SUCCESSFULL_ORDERS_LIST_SENDING_LOG = (
    'Orders list was successfully created and sended'
)

ORDERS_BEGGINING_MESSAGE = '*Ваши заявки:*\n\n'


async def get_user_orders(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    set_log_user(username=context.user_data.get('username'))
    logger.info(USER_REQUESTING_HIS_ORDERS_LOG)

    user_id = context.user_data['user_id']

    query = update.callback_query
    await query.answer()

    keyboard = await get_keyboard_for_current_user(
        user_id=user_id,
        context=context,
        query_data=query.data
    )

    try:
        async with context.session_maker() as session:
            db_user = await users_crud.get_by_id(id=user_id, session=session)
            orders = await orders_crud.get_user_orders(
                session=session,
                user=db_user
            )
            orders_msg = ''.join([str(order) for order in orders])
    except SQLAlchemyError:
        await exception_message_handler(query=query)
        raise

    await query.edit_message_text(
        ORDERS_BEGGINING_MESSAGE + orders_msg,
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    logger.info(SUCCESSFULL_ORDERS_LIST_SENDING_LOG)

    return HandlersRouter.USER_ROUTES

user_orders_handler = CallbackQueryHandler(
    get_user_orders,
    pattern=MY_ORDERS_CALLBACK_PATTERN
)
