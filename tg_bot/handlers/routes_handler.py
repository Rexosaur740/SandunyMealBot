from telegram.ext import ConversationHandler

from handlers import HandlersRouter
from handlers.add_order import add_order_handlers
from handlers.change_role import (
    back_handler,
    choose_role_handler,
    choose_user_handler,
    enter_handler,
    wrong_text_handler
)
from handlers.excel import get_excel_handler
from handlers.show_day_orders import day_orders_handlers
from handlers.show_user_orders import user_orders_handler
from handlers.start import start_handler
from handlers.update_order import updating_handlers
from handlers.user_registry import register_handler
from handlers.waiting import waiting_handler


main_conv_handler = ConversationHandler(
    entry_points=[start_handler],
    states={
        HandlersRouter.USER_ROUTES:
            [
                waiting_handler,
                user_orders_handler,
                get_excel_handler,
                enter_handler
            ] +
            add_order_handlers +
            updating_handlers +
            day_orders_handlers,
        HandlersRouter.USER_REG: [register_handler],
        HandlersRouter.CHANGE_ROLE: [
            choose_user_handler,
            back_handler,
            wrong_text_handler
        ],
        HandlersRouter.CHOOSE_ROLE: [choose_role_handler, waiting_handler]
    },
    fallbacks=[start_handler],
)
