from loguru import logger
from telegram import InlineKeyboardMarkup, Update
from telegram.ext import CallbackQueryHandler

from core.constants import WAITING_MESSAGE
from core.dependencies import CustomContext
from core.logging import set_log_user
from handlers import HandlersRouter
from services.keyboard import get_keyboard_for_current_user
from services.utils import clear_attachments

WAITING_CALLBACK_PATTERN = r'^waiting$'

USER_RETURNED_TO_WAITING_INPUT_POINT_LOG = (
    'User returned to base conversation'
)


async def waiting_user_input(
    update: Update,
    context: CustomContext
) -> int:
    set_log_user(username=context.user_data.get('username'))

    logger.info(USER_RETURNED_TO_WAITING_INPUT_POINT_LOG)

    await clear_attachments(context=context, update=update)
    if start_msg_id := context.chat_data.get('start_msg_id'):
        await update.effective_chat.delete_message(
            message_id=start_msg_id
        )
        context.chat_data.pop('start_msg_id')

    query = update.callback_query
    await query.answer()

    user_id = context.user_data['user_id']
    keyboard = await get_keyboard_for_current_user(
        user_id=user_id,
        context=context
    )

    await query.edit_message_text(
        WAITING_MESSAGE,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return HandlersRouter.USER_ROUTES


waiting_handler = CallbackQueryHandler(
    waiting_user_input,
    pattern=WAITING_CALLBACK_PATTERN
)
