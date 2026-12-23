from loguru import logger
from telegram import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

from core.constants import (
    DATABASE_ERROR_MESSAGE_LOG, GET_BACK_MESSAGE, WAITING_CALLBACK
)

ERROR_MESSAGE = (
    'Возникла ошибка в вашем запросе. Чтобы вернуться нажимте кнопку '
    '"Вернуться"'
)

ERROR_KEYBOARD = InlineKeyboardMarkup(
    [[InlineKeyboardButton(
        text=GET_BACK_MESSAGE,
        callback_data=WAITING_CALLBACK
    )]]
)


async def exception_message_handler(query: CallbackQuery):
    logger.exception(DATABASE_ERROR_MESSAGE_LOG)

    await query.edit_message_text(
        text=ERROR_MESSAGE,
        reply_markup=ERROR_KEYBOARD
    )
