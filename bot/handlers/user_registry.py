from telegram import ForceReply, Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    CallbackContext,
    MessageHandler,
    filters
)

async def user_registry(
    update: Update,
    context: CallbackContext
) -> None:
    """
    Обработчик для регистрации нового пользователя
    """
    await update.message.reply_text(f'')