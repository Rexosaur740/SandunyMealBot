from telegram import Update

from core.dependencies import CustomContext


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
