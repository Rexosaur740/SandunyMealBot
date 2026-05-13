from telegram import ForceReply, Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters
)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Команда для запуска бота у пользователя.
    Если пользователь не зарегистрирован, то бот запросит фамилию и имя.
    Если такой пользователь уже существует, то поприветствует его
    """
    user = update.effective_user
    if True:
        await update.message.reply_text('Введите фамилию и имя')
    else:
        await update.message.reply_text('С возвращением, пользователь')
    