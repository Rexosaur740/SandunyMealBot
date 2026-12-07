import logging

from telegram import ForceReply, InlineKeyboardMarkup, Update
from telegram.ext import CommandHandler

from core.dependencies import CustomContext
from crud.user import users_crud
from handlers import HandlersRouter
from services.keyboard import get_keyboard_for_current_user


async def start(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    user = update.effective_user
    logging.info(update.message.text)

    async with context.session_maker() as session:
        db_user = await users_crud.get_by_tg_id(user.id, session=session)
        first_name = db_user.first_name
        last_name = db_user.last_name
        user_id = db_user.id

    if db_user is not None:
        await update.effective_chat.delete_message(
            message_id=update.effective_message.message_id
        )

        context.user_data['user_id'] = user_id
        keyboard = await get_keyboard_for_current_user(
            user_id=user_id,
            context=context
        )

        msg = (
            f'С возвращением, {last_name} {first_name}. ' +
            'Выберите опцию.'
        )
        await update.message.reply_text(
            msg,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

        return HandlersRouter.USER_ROUTES

    await update.message.reply_text(
            text='Необходимо зарегистрироваться. Укажите свои Фамилию и Имя',
            reply_markup=ForceReply()
        )
    return HandlersRouter.USER_REG

start_handler = CommandHandler('start', start)
