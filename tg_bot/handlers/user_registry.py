import re

from loguru import logger
from sqlalchemy.exc import SQLAlchemyError
from telegram import ForceReply, InlineKeyboardMarkup, Update
from telegram import User as TelegramUser
from telegram.ext import MessageHandler

from core.constants import UserRole, DATABASE_ERROR_MESSAGE_LOG
from core.dependencies import CustomContext
from core.logging import set_log_user
from crud.user import users_crud
from handlers import HandlersRouter
from services.keyboard import get_keyboard_for_current_user

FULLNAME_PATTERN = r'^(?P<last_name>[А-ЯЁа-яё]+) (?P<first_name>[А-ЯЁа-яё]+)'

MISMATCH_NAME_ERROR_MESSAGE = (
    'Введите корректные фамилию и имя на русском языке.'
)

SUCCESSFULL_REGISTRATION_MESSAGE = (
    'Добро пожаловать, {first_name}! Выберите опцию.'
)
SUCCESSFULL_LOG_MESSAGE = (
    '@{username} was successfully registered with role: {role}'
)
FIRST_USER_WITH_ADMIN_ROLE_REGISTRATION_LOG = (
    '@{username} would be registered as ADMIN'
)


async def register_user(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    telegram_user: TelegramUser = update.effective_user
    name_msg = update.effective_message
    set_log_user(username=telegram_user.username)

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
        logger.info(FIRST_USER_WITH_ADMIN_ROLE_REGISTRATION_LOG.format(
            username=telegram_user.username
        ))

    try:
        async with context.session_maker() as session:
            db_user = await users_crud.create(
                data_in=user_data,
                session=session
            )

            first_name, last_name, user_id, role = (
                db_user.first_name, db_user.last_name, db_user.id, db_user.role
            )
    except SQLAlchemyError:
        logger.error(DATABASE_ERROR_MESSAGE_LOG)
        raise

    context.user_data['user_id'] = user_id

    keyboard = await get_keyboard_for_current_user(
        user_id=user_id,
        context=context
    )
    await update.message.reply_text(
        SUCCESSFULL_REGISTRATION_MESSAGE.format(first_name=first_name),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    await update.effective_chat.delete_messages(
        message_ids=[message.message_id, context.user_data['reg_msg_id']]
    )

    logger.info(
        SUCCESSFULL_LOG_MESSAGE.format(
            username=telegram_user.username,
            role=role
        )
    )

    return HandlersRouter.USER_ROUTES


register_handler = MessageHandler(
    filters=None,
    callback=register_user
)
