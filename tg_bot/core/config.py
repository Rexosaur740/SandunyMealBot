import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    BOT_TOKEN = os.getenv('BOT_TOKEN')

    DB_HOST = os.getenv('DB_HOST')
    DB_USER = os.getenv('DB_USER')
    DB_PASSWORD = os.getenv('DB_PASSWORD')
    DB_PORT = os.getenv('DB_PORT')
    DB_NAME = os.getenv('DB_NAME')

    def get_db_url(self) -> str:
        return 'sqlite+aiosqlite:///../sqlite.db'
        # return (f'postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}@'
        #         f'{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}')


settings = Settings()
