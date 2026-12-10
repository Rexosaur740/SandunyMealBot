import logging
import re

from telegram import ForceReply, InlineKeyboardMarkup, Update
from telegram import User as TelegramUser
from telegram.ext import MessageHandler

from core.constants import UserRole
from core.dependencies import CustomContext
from crud.user import users_crud
from handlers import HandlersRouter
from services.keyboard import get_keyboard_for_current_user

FULLNAME_PATTERN = r'^(?P<last_name>[А-Я][а-яё]+) (?P<first_name>[А-Я][а-я]+)'
MISMATCH_NAME_ERROR_MESSAGE = (
    'Введите корректные фамилию и имя на русском языке.'
)


async def register_user(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    telegram_user: TelegramUser = update.effective_user
    name_msg = update.effective_message

    try:
        pattern = FULLNAME_PATTERN
        message = update.message
        match = re.search(pattern=pattern, string=message.text)
        if not match:
            reg_msg = await update.message.reply_text(
                text=MISMATCH_NAME_ERROR_MESSAGE,
                reply_markup=ForceReply()
            )
            await update.effective_chat.delete_messages(
                message_ids=[context.user_data['reg_msg_id'], name_msg.id]
            )
            context.user_data['reg_msg_id'] = reg_msg.id

            return HandlersRouter.USER_REG
        last_name, first_name = match.groups()

        user_data = {
            'username': telegram_user.username,
            'telegram_id': telegram_user.id,
            'first_name': first_name.capitalize(),
            'last_name': last_name.capitalize()
        }

        if context.bot_data.get('is_first_launch'):
            user_data.update({'role': UserRole.ADMIN})
            context.bot_data['is_first_launch'] = False

        logging.info(user_data)
        async with context.session_maker() as session:

            db_user = await users_crud.create(
                data_in=user_data,
                session=session
            )

            first_name, last_name, user_id = (
                db_user.first_name, db_user.last_name, db_user.id
            )

        context.user_data['user_id'] = user_id

        keyboard = await get_keyboard_for_current_user(
            user_id=user_id,
            context=context
        )
        await update.message.reply_text(
            f'Добро пожаловать, {first_name}! Выберите опцию',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        await update.effective_chat.delete_messages(
            message_ids=[message.message_id, context.user_data['reg_msg_id']]
        )

        return HandlersRouter.USER_ROUTES
    except Exception as e:
        logging.error(e)
        return HandlersRouter.START


register_handler = MessageHandler(
    filters=None,
    callback=register_user
)
