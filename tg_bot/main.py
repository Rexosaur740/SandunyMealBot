import logging

from telegram.ext import ApplicationBuilder

from core import settings
from core.dependencies import custom_context_types
from db.database import async_session_maker
from handlers.routes_handler import main_conv_handler
from services.utils import init_first_user_as_admin


logging.basicConfig(
    format="%(asctime)s | %(name)s | %(levelname)s - %(message)s",
    level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.ERROR)

logger = logging.getLogger(__name__)

bot = ApplicationBuilder().token(settings.BOT_TOKEN).context_types(
    context_types=custom_context_types
).post_init(init_first_user_as_admin).proxy(settings.get_proxy_url()).build()


def main():
    bot.bot_data['session_maker'] = async_session_maker
    bot.add_handler(main_conv_handler)
    bot.run_polling()


if __name__ == "__main__":
    main()
