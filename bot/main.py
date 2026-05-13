import logging
import sys
from pathlib import Path

from telegram import Update
from telegram.ext import (
    Application,
    CallbackContext,
    CommandHandler,
    ConversationHandler,
    ContextTypes,
    filters,
    MessageHandler
)
from sqlalchemy import select

from db.database import async_session_maker
from db.models import User

# Enable logging
logging.basicConfig(
    format="%(asctime)s | %(name)s | %(levelname)s - %(message)s",
    level=logging.INFO
)
# set higher logging level for httpx to avoid all GET and POST requests being
# logged
logging.getLogger("httpx").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)

ANON, USER = range(2)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    telegram_id = update.effective_user.id
    telegram_nickname = update.effective_user.name
    async with async_session_maker() as session:
        # Проверяем, есть ли пользователь
        result = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            await update.message.reply_text(
                f'Привет, {telegram_nickname}! Введи свою фамилию и имя.'
            )
            return ANON
        else:
            full_name = user.last_name + user.first_name
            await update.message.reply_text(
                f'С возвращением, {full_name}! Твоя роль: {user.role}.'
            )
            return USER


async def register_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    telegram_id = update.effective_user.id
    telegram_nickname = update.effective_user.name[1:]
    last_name, first_name = CallbackContext.matches()[:2]
    async with async_session_maker() as session:
        user = User(
            telegram_id=telegram_id,
            username=telegram_nickname,
            last_name=last_name,
            first_name=first_name
        )
        session.add(user)
        await session.commit()
    await update.message.reply_text(f'Привет, {user.last_name} {user.first_name}')


def main() -> None:
    """Start the bot."""
    # Create the Application and pass it your bot's token.
    application = Application.builder().token(token=settings.BOT_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler('start', start),],
        states={
            ANON: [MessageHandler(filters.Regex(r'^(?P<last_name>\w+)\s(?P<first_name>\w+)$'),register_user),],
            USER: []
        },
        fallbacks=[CommandHandler('start', start),]
    )

    application.add_handler(conv_handler)
    # on different commands - answer in Telegram
    # application.add_handler(CommandHandler('start', start))
    # application.add_handler(CommandHandler('register', register_user))

    # Run the bot until the user presses Ctrl-C
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from config import settings
    main()
