import logging

from telegram import ForceReply, InlineKeyboardMarkup, Update
from telegram.ext import CommandHandler

from core.dependencies import CustomContext
from crud.user import users_crud
from handlers import HandlersRouter
from services.keyboard import get_keyboard_for_current_user

WELCOME_MESSAGE = (
    'С возвращением, {last_name} {first_name}. '
    'Выберите опцию.'
)
REGISTRATION_MESSAGE = (
    'Необходимо зарегистрироваться. Укажите свои Фамилию и Имя'
)


async def start(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    user = update.effective_user
    context.chat_data['start_msg_id'] = update.effective_message.id

    async with context.session_maker() as session:
        db_user = await users_crud.get_by_tg_id(user.id, session=session)
        if db_user:
            first_name = db_user.first_name
            last_name = db_user.last_name
            user_id = db_user.id

    if db_user is not None:
        context.user_data['user_id'] = user_id
        keyboard = await get_keyboard_for_current_user(
            user_id=user_id,
            context=context
        )

        await update.message.reply_text(
            WELCOME_MESSAGE.format(first_name=first_name, last_name=last_name),
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

        if start_msg_id := context.chat_data.get('start_msg_id'):
            await update.effective_chat.delete_message(
                message_id=start_msg_id
            )
            context.chat_data.pop('start_msg_id')

        return HandlersRouter.USER_ROUTES

    reg_msg = await update.message.reply_text(
            text=REGISTRATION_MESSAGE,
            reply_markup=ForceReply()
        )
    if start_msg_id := context.chat_data.get('start_msg_id'):
        await update.effective_chat.delete_message(
            message_id=start_msg_id
        )
        context.chat_data.pop('start_msg_id')
    context.user_data['reg_msg_id'] = reg_msg.id
    return HandlersRouter.USER_REG

start_handler = CommandHandler('start', start)
