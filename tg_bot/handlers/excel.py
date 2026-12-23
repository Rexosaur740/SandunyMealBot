import datetime as dt
from zoneinfo import ZoneInfo

from loguru import logger
from sqlalchemy.exc import SQLAlchemyError
from telegram import Update, InlineKeyboardMarkup
from telegram.ext import CallbackQueryHandler

from core.constants import (
    FORBIDDEN_ERROR_MESSAGE,
    USER_HAS_NO_RIGHTS_LOG,
    UserRole
)
from core.dependencies import CustomContext
from core.logging import set_log_user
from core.config import settings
from crud.order import orders_crud
from crud.user import users_crud
from handlers import HandlersRouter
from services.excel import get_excel_file
from services.exceptions import exception_message_handler
from services.keyboard import get_keyboard_for_current_user
from services.utils import clear_attachments

EXCEL_PATTERN = r'^get_excel$'

EXCEL_FORMING_LOG = 'User requested excel file'
SUCCCESSFULL_EXCEL_FILE_CREATE_LOG = (
    'Excel file successfully created and sended'
)


async def get_excel(
    update: Update,
    context: CustomContext
):
    set_log_user(username=context.user_data.get('username'))
    logger.info(EXCEL_FORMING_LOG)

    await clear_attachments(context, update)

    query = update.callback_query
    await query.answer()

    user_id = context.user_data['user_id']

    message_id = update.effective_message.message_id

    now = dt.datetime.now(tz=ZoneInfo(settings.LOCAL_TIMEZONE))
    today = now.date()

    try:
        async with context.session_maker() as session:
            orders = await orders_crud.get_multi_by_date(
                date=today,
                session=session
            )
            current_user = await users_crud.get_by_id(
                id=user_id,
                session=session
            )
            current_user_role = current_user.role

            excel_file = get_excel_file(sql_rows_list=orders, date=today)
    except SQLAlchemyError:
        await exception_message_handler(query=query)
        raise

    keyboard = await get_keyboard_for_current_user(
        user_id=user_id,
        context=context
    )

    if current_user_role != UserRole.ADMIN:
        logger.warning(USER_HAS_NO_RIGHTS_LOG)
        await query.edit_message_text(
            text=FORBIDDEN_ERROR_MESSAGE,
            reply_markup=keyboard
        )

        return HandlersRouter.USER_ROUTES

    doc_message = await update.effective_chat.send_document(
        document=excel_file,
        filename=f'report_from_{today.strftime('%d_%m_%Y')}.xlsx'
    )
    context.chat_data['attachment_message'] = doc_message

    await update.effective_chat.send_message(
        text='Отчет готов. Выберите опцию.',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    await update.effective_chat.delete_message(
        message_id=message_id
    )

    logger.info(SUCCCESSFULL_EXCEL_FILE_CREATE_LOG)

    return HandlersRouter.USER_ROUTES

get_excel_handler = CallbackQueryHandler(get_excel, pattern=EXCEL_PATTERN)
