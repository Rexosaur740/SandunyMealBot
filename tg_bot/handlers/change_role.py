import re

from loguru import logger
from sqlalchemy.exc import SQLAlchemyError
from telegram import InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import CallbackQueryHandler, filters, MessageHandler

from core.constants import (
    CHANGE_ROLE_CALLBACK,
    CHANGE_USER_CALLBACK,
    CHOOSE_ROLE_CALLBACK,
    DATABASE_ERROR_MESSAGE_LOG,
    FORBIDDEN_ERROR_MESSAGE,
    ROLES_TRANSCRIPTION,
    WAITING_MESSAGE,
    USER_HAS_NO_RIGHTS_LOG,
    UserRole
)
from core.dependencies import CustomContext
from core.logging import set_log_user
from crud.user import users_crud
from handlers import HandlersRouter
from services.exceptions import (
    ERROR_KEYBOARD,
    ERROR_MESSAGE,
    exception_message_handler
)
from services.keyboard import (
    get_keyboard_for_current_user,
    get_keyboard_with_roles
)

USER_ROLES_SET = frozenset([str(role) for role in list(UserRole)])

CHOOSE_USER_MESSAGE = (
    'Введите имя пользователя в формате `@username` или '
    '`Назад`, чтобы вернуться'
)
CHANGE_HIMSELF_ERROR_MESSAGE = (
    'Нельзя изменить роль самому себе. Укажите другого пользователя'
)
NOT_FOUND_ERROR_MESSAGE = (
    'Пользователь с таким никнеймом не найден '
    'или не зарегистрирован в боте\\.\n'
    'Введите корректный никнейм в формате `@username`'
)
CHOOSE_ROLE_MESSAGE = (
    'Выберите роль для пользователя *{last_name} {first_name}*\\.'
)
SUCCESSFULL_CHANGE_MESSAGE = (
    'Роль для пользователя `{last_name} {first_name}` '
    'успешно изменена на `{role}`\\.\n'
    'Можно изменить роль на другую либо выбрать другого пользователя\\.\n'
    'Чтобы вернуться нажмите *Продолжить*\\.'
)

USER_ENTER_CHANGING_CONVERSATION_LOG = 'User enters role changing conversation'
USER_QUIT_CHANGING_CONVERSATION_LOG = 'User quits role changing conversation'
USER_CHOOSEN_OTHER_USER_LOG = 'User changing @{username} role'
USER_NOT_FOUND_LOG = 'User with @{username} not found'
USER_CHANGING_HIMSELF_LOG = 'User tried to change his role'
USER_CHOOSE_DIFFERENT_USER_LOG = 'User get back to choose_user handler'
USER_CHANGING_ROLE_LOG = 'User changing @{username} role to {role}'
USER_SUCCESSFULL_ROLE_ACTION_LOG = (
    '@{username} role successfully changed to {role}'
)
USER_WRONG_INPUT_LOG = 'User wrong input'

USERNAME_PATTERN = r'^@(?P<username>[a-zA-Z0-9_]+)'
BACK_PATTERN = r'^(н|Н)азад'
EMPTY_ROLE_CALLBACK = 'choose_role'


async def entering_changing_conversation(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    set_log_user(username=context.user_data.get('username'))
    logger.info(USER_ENTER_CHANGING_CONVERSATION_LOG)

    query = update.callback_query
    await query.answer()

    init_message = update.effective_message
    context.chat_data['init_msg_id'] = init_message.id

    await query.edit_message_text(
        CHOOSE_USER_MESSAGE,
        parse_mode=ParseMode.MARKDOWN_V2
    )

    return HandlersRouter.CHANGE_ROLE


async def return_to_beginning(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    set_log_user(username=context.user_data.get('username'))
    logger.info(USER_QUIT_CHANGING_CONVERSATION_LOG)

    user_input = update.effective_message
    input_id = user_input.id

    user_id = context.user_data.get('user_id')
    keyboard = await get_keyboard_for_current_user(
        user_id=user_id,
        context=context
    )

    await update.effective_chat.send_message(
        text=WAITING_MESSAGE,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    await update.effective_chat.delete_messages(
        message_ids=[input_id, context.chat_data.get('init_msg_id')]
    )

    if context.chat_data.get('target_user_username'):
        context.chat_data.pop('target_user_username')

    return HandlersRouter.USER_ROUTES


async def choose_user(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    set_log_user(username=context.user_data.get('username'))

    user_input = update.effective_message
    chat = update.effective_chat
    target_user_username = re.search(
        USERNAME_PATTERN,
        user_input.text
    ).group('username')
    context.chat_data['target_user_username'] = target_user_username

    logger.info(
        USER_CHOOSEN_OTHER_USER_LOG.format(username=target_user_username)
    )

    try:
        async with context.session_maker() as session:
            current_user = await users_crud.get_by_id(
                id=context.user_data['user_id'],
                session=session
            )
            current_user_role = current_user.role

            user = await users_crud.get_by_username(
                username=target_user_username,
                session=session
            )
            if user is not None:
                context.chat_data['target_user_id'] = user.id
                target_first_name = user.first_name
                target_last_name = user.last_name
    except SQLAlchemyError:
        logger.exception(DATABASE_ERROR_MESSAGE_LOG)
        error_msg = await chat.send_message(
            text=ERROR_MESSAGE,
            reply_markup=ERROR_KEYBOARD
        )
        await chat.delete_messages(
            message_ids=[
                user_input.id,
                context.chat_data.get('init_msg_id')
            ]
        )
        context.chat_data['init_msg_id'] = error_msg.id
        raise

    if current_user_role != UserRole.ADMIN:
        logger.warning(USER_HAS_NO_RIGHTS_LOG)
        keyboard = await get_keyboard_for_current_user(
            user_id=context.user_data['user_id'],
            context=context
        )
        await chat.send_message(
            text=FORBIDDEN_ERROR_MESSAGE,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        await chat.delete_messages(
            message_ids=[
                user_input.id,
                context.chat_data.get('init_msg_id')
            ]
        )
        context.chat_data.pop('init_msg_id')
        context.chat_data.pop('target_user_username')

        return HandlersRouter.USER_ROUTES

    if not context.chat_data.get('target_user_id'):
        logger.error(USER_NOT_FOUND_LOG.format(username=target_user_username))
        new_init_msg = await chat.send_message(
            text=NOT_FOUND_ERROR_MESSAGE,
            parse_mode=ParseMode.MARKDOWN_V2
        )
        await chat.delete_messages(
            message_ids=[
                user_input.id,
                context.chat_data.get('init_msg_id')
            ]
        )
        context.chat_data['init_msg_id'] = new_init_msg.id
        context.chat_data.pop('target_user_username')

        return HandlersRouter.CHANGE_ROLE

    is_user_changing_himself = (
        context.user_data.get('user_id') ==
        context.chat_data.get('target_user_id')
    )
    if is_user_changing_himself:
        logger.warning(USER_CHANGING_HIMSELF_LOG)
        new_init_msg = await chat.send_message(
            text=CHANGE_HIMSELF_ERROR_MESSAGE
        )
        await chat.delete_messages(
            message_ids=[
                user_input.id,
                context.chat_data.get('init_msg_id')
            ]
        )
        context.chat_data['init_msg_id'] = new_init_msg.id
        context.chat_data.pop('target_user_id')
        context.chat_data.pop('target_user_username')

        return HandlersRouter.CHANGE_ROLE

    keyboard = get_keyboard_with_roles()

    new_init_msg = await chat.send_message(
        text=CHOOSE_ROLE_MESSAGE.format(
            first_name=target_first_name,
            last_name=target_last_name
        ),
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    await chat.delete_messages(
        message_ids=[
            user_input.id,
            context.chat_data.get('init_msg_id')
        ]
    )
    context.chat_data['init_msg_id'] = new_init_msg.id

    return HandlersRouter.CHOOSE_ROLE


async def choose_role(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    set_log_user(username=context.user_data.get('username'))

    query = update.callback_query
    await query.answer()
    data = query.data

    callback_match = re.search(CHOOSE_ROLE_CALLBACK, data)
    callback_text = callback_match.group('text')
    if callback_text == CHANGE_USER_CALLBACK:
        logger.info(USER_CHOOSE_DIFFERENT_USER_LOG)
        new_init_msg = await update.effective_chat.send_message(
            text=CHOOSE_USER_MESSAGE,
            parse_mode=ParseMode.MARKDOWN_V2
        )
        await update.effective_chat.delete_message(
            message_id=context.chat_data.get('init_msg_id')
        )
        context.chat_data['init_msg_id'] = new_init_msg.id

        return HandlersRouter.CHANGE_ROLE

    elif callback_text in USER_ROLES_SET:
        logger.info(USER_CHANGING_ROLE_LOG.format(
            username=context.chat_data.get('target_user_username'),
            role=ROLES_TRANSCRIPTION[callback_text]
        ))
        updated_data = {'role': callback_text}
        try:
            async with context.session_maker() as session:
                target_user = await users_crud.get_by_id(
                    id=context.chat_data.get('target_user_id'),
                    session=session
                )
                updated_user = await users_crud.update(
                    db_obj=target_user,
                    data_in=updated_data,
                    session=session
                )
                target_first_name = updated_user.first_name
                target_last_name = updated_user.last_name
                updated_role = updated_user.role
        except SQLAlchemyError:
            await exception_message_handler(query=query)
            raise

        keyboard = get_keyboard_with_roles()
        await query.edit_message_text(
            text=SUCCESSFULL_CHANGE_MESSAGE.format(
                first_name=target_first_name,
                last_name=target_last_name,
                role=ROLES_TRANSCRIPTION[updated_role]
            ),
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        logger.info(USER_SUCCESSFULL_ROLE_ACTION_LOG.format(
            username=context.chat_data.get('target_user_username'),
            role=ROLES_TRANSCRIPTION[updated_role]
        ))
        context.chat_data.pop('target_user_username')
        context.chat_data.pop('target_user_id')

    return HandlersRouter.CHOOSE_ROLE


async def wrong_input(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    set_log_user(username=context.user_data.get('username'))
    logger.info(USER_WRONG_INPUT_LOG)

    user_input = update.effective_message

    new_init_msg = await update.effective_chat.send_message(
        text=CHOOSE_USER_MESSAGE,
        parse_mode=ParseMode.MARKDOWN_V2
    )

    await update.effective_chat.delete_messages(
        message_ids=[user_input.id, context.chat_data.get('init_msg_id')]
    )

    context.chat_data['init_msg_id'] = new_init_msg.id

    return HandlersRouter.CHANGE_ROLE


enter_handler = CallbackQueryHandler(
    callback=entering_changing_conversation,
    pattern=CHANGE_ROLE_CALLBACK
)
choose_user_handler = MessageHandler(
    filters=filters.Regex(USERNAME_PATTERN),
    callback=choose_user
)
back_handler = MessageHandler(
    filters=filters.Regex(BACK_PATTERN),
    callback=return_to_beginning
)
choose_role_handler = CallbackQueryHandler(
    callback=choose_role,
    pattern=CHOOSE_ROLE_CALLBACK
)
wrong_text_handler = MessageHandler(
    filters=filters.TEXT,
    callback=wrong_input
)
