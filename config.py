import os


class Settings:
    BOT_TOKEN = os.getenv('BOT_TOKEN')

    DB_HOST = os.getenv('DB_HOST')
    DB_USER = os.getenv('DB_USER')
    DB_PASSWORD = os.getenv('DB_PASSWORD')
    DB_PORT = os.getenv('DB_PORT')
    DB_NAME = os.getenv('DB_NAME')

    DPI_PROXY_HOST = os.getenv('DPI_PROXY_HOST')
    DPI_PROXY_PORT = os.getenv('DPI_PROXY_PORT')

    def get_db_url(self) -> str:
        "Returns database "
        return (f'postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}@'
                f'{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}')

    def get_proxy(self) -> str:
        return (f'socks5://{self.DPI_PROXY_HOST}:{self.DPI_PROXY_PORT}')


settings = Settings()
