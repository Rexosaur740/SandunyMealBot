from telegram import InlineKeyboardMarkup, Update
from telegram.ext import CallbackQueryHandler

from core.dependencies import CustomContext
from handlers import HandlersRouter
from services.keyboard import get_keyboard_for_current_user


async def waiting_user_input(
    update: Update,
    context: CustomContext
) -> int:
    query = update.callback_query
    await query.answer()

    user_id = context.user_data['user_id']
    keyboard = await get_keyboard_for_current_user(
        user_id=user_id,
        context=context
    )

    await query.edit_message_text(
        'Выберите опцию',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return HandlersRouter.USER_ROUTES


waiting_handler = CallbackQueryHandler(
    waiting_user_input,
    pattern=r'^waiting$'
)
