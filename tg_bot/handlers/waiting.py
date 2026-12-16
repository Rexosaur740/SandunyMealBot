from telegram import InlineKeyboardMarkup, Update
from telegram.ext import CallbackQueryHandler

from core.constants import WAITING_MESSAGE
from core.dependencies import CustomContext
from handlers import HandlersRouter
from services.keyboard import get_keyboard_for_current_user
from services.utils import clear_attachments


async def waiting_user_input(
    update: Update,
    context: CustomContext
) -> int:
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
    pattern=r'^waiting$'
)
