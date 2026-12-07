from sqlalchemy.ext.asyncio import async_sessionmaker
from telegram.ext import CallbackContext, ContextTypes


class CustomContext(CallbackContext):
    @property
    def session_maker(self) -> async_sessionmaker:
        return self.application.bot_data['session_maker']


custom_context_types = ContextTypes(context=CustomContext)
