from telegram import InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import CallbackQueryHandler

from core.dependencies import CustomContext
from crud.order import orders_crud
from crud.user import users_crud
from handlers import HandlersRouter
from services.keyboard import get_keyboard_for_current_user


async def get_user_orders(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    user_id = context.user_data['user_id']

    query = update.callback_query
    await query.answer()

    keyboard = await get_keyboard_for_current_user(
        user_id=user_id,
        context=context,
        query_data=query.data
    )

    async with context.session_maker() as session:
        db_user = await users_crud.get_by_id(id=user_id, session=session)
        orders = await orders_crud.get_user_orders(
            session=session,
            user=db_user
        )
        msg_entities = [str(order) for order in orders]

    await query.edit_message_text(
        '*Ваши заявки:*\n\n' + ''.join(msg_entities),
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    return HandlersRouter.USER_ROUTES

user_orders_handler = CallbackQueryHandler(
    get_user_orders,
    pattern=r'^my_orders$'
)
