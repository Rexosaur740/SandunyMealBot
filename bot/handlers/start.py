import re

from telegram import ForceReply, Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /start is issued."""
    user = update.effective_user
    nickname = re.match(r'^@(?P<nickname>\w+)$', user.name).group('nickname')
    await update.message.reply_html(f'Hi {nickname}!')