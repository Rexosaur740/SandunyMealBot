import os
from typing import Literal

from dotenv import load_dotenv

POSTGRES_URL = (
    'postgresql+asyncpg://{postgres_user}:{postgres_password}@'
    '{postgres_server}:{postgres_port}/{postgres_db}'
)
PROXY_URL = 'socks5://{proxy_host}:{proxy_port}'

load_dotenv()


class Settings:
    BOT_TOKEN = os.getenv('BOT_TOKEN')

    POSTGRES_SERVER = os.getenv('POSTGRES_SERVER')
    POSTGRES_USER = os.getenv('POSTGRES_USER')
    POSTGRES_PASSWORD = os.getenv('POSTGRES_PASSWORD')
    POSTGRES_PORT = os.getenv('POSTGRES_PORT')
    POSTGRES_DB = os.getenv('POSTGRES_DB')

    PROXY_HOST = os.getenv('PROXY_HOST')
    PROXY_PORT = os.getenv('PROXY_PORT')

    log_level: Literal[
        'DEBUG',
        'INFO',
        'WARNING',
        'ERROR',
        'CRITICAL'
    ] = os.getenv('LOG_LEVEL', 'INFO')
    # log_dir: Path = BASE_DIR / '.logs'
    # log_max_bytes: int = Field(default=5 * 1024 * 1024, gt=0)
    # log_backup_count: int = Field(default=5, ge=0)

    LOCAL_TIMEZONE = os.getenv('LOCAL_TIMEZONE', 'Asia/Novosibirsk')

    def get_proxy_url(self) -> str:
        return PROXY_URL.format(
            proxy_host=self.PROXY_HOST,
            proxy_port=self.PROXY_PORT
        )

    def get_db_url(self) -> str:
        return POSTGRES_URL.format(
            postgres_user=self.POSTGRES_USER,
            postgres_password=self.POSTGRES_PASSWORD,
            postgres_server=self.POSTGRES_SERVER,
            postgres_port=self.POSTGRES_PORT,
            postgres_db=self.POSTGRES_DB
        )


settings = Settings()
