# db/database.py
import sys
from pathlib import Path

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import settings

DATABASE_URL = settings.get_db_url()

engine = create_async_engine(
    DATABASE_URL,
    echo=True,
)

async_session_maker = async_sessionmaker(engine, expire_on_commit=False)

# Функция для получения сессии (понадобится в хэндлерах)
async def get_db():
    async with async_session_maker as session:
        yield session
