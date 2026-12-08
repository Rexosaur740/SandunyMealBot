from sqlalchemy import select
from telegram import Update
from telegram.ext import Application

from core.dependencies import CustomContext
from crud.user import users_crud
from db.database import async_session_maker


async def clear_attachments(
    context: CustomContext,
    update: Update
) -> None:
    if not context.chat_data.get('attachment_message'):
        return

    await update.effective_chat.delete_message(
        message_id=context.chat_data['attachment_message'].message_id
    )
    context.chat_data.pop('attachment_message')


async def init_first_user_as_admin(bot: Application) -> None:
    async with async_session_maker() as session:
        all_users = await users_crud.get_multi(
            session=session,
            statement=select(users_crud.model)
        )

        is_first_launch = len(all_users) == 0

    bot.bot_data['is_first_launch'] = is_first_launch
