from telegram.ext import ApplicationBuilder

from core import settings
from core.dependencies import custom_context_types
from core.logging import configure_loguru, log_context
from db.database import async_session_maker
from handlers.routes_handler import main_conv_handler
from services.utils import init_first_user_as_admin


bot = ApplicationBuilder().token(settings.BOT_TOKEN).context_types(
    context_types=custom_context_types
).proxy(settings.get_proxy_url()).post_init(init_first_user_as_admin).build()


def main():
    configure_loguru()
    bot.bot_data['session_maker'] = async_session_maker
    bot.add_handler(main_conv_handler)
    with log_context():
        bot.run_polling()


if __name__ == "__main__":
    main()
