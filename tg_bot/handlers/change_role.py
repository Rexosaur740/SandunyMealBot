from telegram import Update
from telegram.ext import CallbackQueryHandler

from core.dependencies import CustomContext
from handlers import HandlersRouter

CHOOSE_USER_MESSAGE = ''
USERNAME_PATTERN = r'^@(?P<username>[a-zA-Z0-9_]+)'


async def entering_changing_conversation(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    return HandlersRouter.CHANGE_ROLE


async def choose_user(
    update: Update,
    context: CustomContext
) -> HandlersRouter:

    return HandlersRouter.USER_ROUTES


async def change_role(
    update: Update,
    context: CustomContext
) -> HandlersRouter:
    query = update.callback_query
    await query.answer()

    return HandlersRouter.USER_ROUTES
