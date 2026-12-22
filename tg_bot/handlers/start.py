from loguru import logger
from sqlalchemy.exc import SQLAlchemyError
from telegram import ForceReply, InlineKeyboardMarkup, Update
from telegram.ext import CommandHandler

from core.constants import DATABASE_ERROR_MESSAGE_LOG
from core.dependencies import CustomContext
from core.logging import set_log_user
from crud.user import users_crud
from handlers import HandlersRouter
from services.keyboard import get_keyboard_for_current_user

START_COMMAND_PATTERN = 'start'

WELCOME_MESSAGE = (
    'С возвращением, {last_name} {first_name}. '
    'Выберите опцию.'
)
REGISTRATION_MESSAGE = (
    'Необходимо зарегистрироваться. Укажите свои Фамилию и Имя'
)
DATABASE_ERROR_MESSAGE = (
    'При загрузке бота возникла ошибка. Попробуйте вернуться к боту позже'
)

USER_START_BOT_LOG = '@{username} start a bot conversation'
USER_FOUND_LOG = (
    '@{username} has been found and has returned to start conversation'
)
USER_REROUTED_TO_MAIN_CONVERSATION_LOG = (
    'All preparations were made and rerouting user to main conversation'
)
NEW_USER_FOUND_LOG = 'Found new user with username @{username} in bot'
REROUTE_NEW_USER_INTO_REGISTRATION_HANDLER_LOG = (
    'Rerouting new user to registration'
)


async def start(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    if error_msg_id := context.chat_data.get('error_msg_id'):
        await update.effective_chat.delete_message(message_id=error_msg_id)
    user = update.effective_user
    context.chat_data['start_msg_id'] = update.effective_message.id

    set_log_user(username=user.username)

    logger.info(USER_START_BOT_LOG.format(username=user.username))

    try:
        async with context.session_maker() as session:
            db_user = await users_crud.get_by_tg_id(user.id, session=session)
            if db_user:
                first_name = db_user.first_name
                last_name = db_user.last_name
                context.user_data['user_id'] = db_user.id
                context.user_data['username'] = db_user.username
    except SQLAlchemyError:
        logger.exception(DATABASE_ERROR_MESSAGE_LOG)

        error_message = await update.effective_chat.send_message(
            text=DATABASE_ERROR_MESSAGE
        )
        await update.effective_chat.delete_message(
            message_id=context.chat_data.get('start_msg_id')
        )

        context.chat_data['error_msg_id'] = error_message.id
        raise

    if context.user_data.get('user_id') is not None:
        logger.info(USER_FOUND_LOG.format(
            username=context.user_data.get('username')
        ))
        keyboard = await get_keyboard_for_current_user(
            user_id=context.user_data.get('user_id'),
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

        logger.info(USER_REROUTED_TO_MAIN_CONVERSATION_LOG)

        return HandlersRouter.USER_ROUTES

    logger.info(NEW_USER_FOUND_LOG.format(username=user.username))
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

    logger.info(REROUTE_NEW_USER_INTO_REGISTRATION_HANDLER_LOG)
    return HandlersRouter.USER_REG

start_handler = CommandHandler(START_COMMAND_PATTERN, start)
