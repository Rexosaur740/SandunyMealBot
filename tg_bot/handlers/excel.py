import datetime as dt
from zoneinfo import ZoneInfo

from telegram import Update, InlineKeyboardMarkup
from telegram.ext import CallbackQueryHandler

from core.dependencies import CustomContext
from crud.order import orders_crud
from handlers import HandlersRouter
from services.excel import get_excel_file
from services.keyboard import get_keyboard_for_current_user
from services.utils import clear_attachments


async def get_excel(
    update: Update,
    context: CustomContext
):
    await clear_attachments(context, update)

    query = update.callback_query
    await query.answer()

    user_id = context.user_data['user_id']

    message_id = update.effective_message.message_id

    now = dt.datetime.now(tz=ZoneInfo('Asia/Novosibirsk'))
    today = now.date()

    async with context.session_maker() as session:
        orders = await orders_crud.get_multi_by_date(
            date=today,
            session=session
        )

        excel_file = get_excel_file(sql_rows_list=orders, date=today)

    keyboard = await get_keyboard_for_current_user(
        user_id=user_id,
        context=context
    )
    doc_message = await update.effective_chat.send_document(
        document=excel_file,
        filename=f'report_from_{today.strftime('%d_%m_%Y')}.xlsx'
    )
    context.chat_data['attachment_message'] = doc_message

    await update.effective_chat.send_message(
        text='Отчет готов. Выберите опцию.',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    await update.effective_chat.delete_message(
        message_id=message_id
    )

    return HandlersRouter.USER_ROUTES

get_excel_handler = CallbackQueryHandler(get_excel, pattern=r'^get_excel$')
