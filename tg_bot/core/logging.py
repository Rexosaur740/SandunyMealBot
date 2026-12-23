import inspect
import logging
import sys
from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import TYPE_CHECKING

from loguru import logger

from core.config import settings

if TYPE_CHECKING:
    from loguru import Record

LOGGING_CONFIGURED_LOG_MESSAGE = 'Logging successfully configured'

LOGGING_FORMAT = (
    '<green>{time:YYYY-MM-DD HH:mm:ss.SSS Z}</green> '
    '| <level>{level: <8}</level> '
    '| <cyan>{extra[username]}</cyan> '
    '| <dim>{name}</dim> '
    '| <level>{message}</level>'
)
SYSTEM_USERNAME = 'SYSTEM'

NO_LOG_FILE = 'none (console only)'

_REROUTED_STDLIB_LOGGERS = ('httpx', 'httpcore')


@dataclass
class LogUser:

    username: str | None = SYSTEM_USERNAME


_log_user: ContextVar[LogUser | None] = ContextVar('log_user', default=None)


@contextmanager
def log_context(username: str = SYSTEM_USERNAME) -> Generator[LogUser]:
    holder = LogUser(username=username)
    token = _log_user.set(holder)
    try:
        yield holder
    finally:
        _log_user.reset(token)


def set_log_user(username: str) -> None:
    holder = _log_user.get()
    if holder is None:
        _log_user.set(LogUser(username=username))
        return
    holder.username = username


def _patch_record(record: 'Record') -> None:
    holder = _log_user.get()
    record['extra'].setdefault(
        'username',
        holder.username if holder else SYSTEM_USERNAME
    )


class InterceptHandler(logging.Handler):

    def emit(self, record: logging.LogRecord) -> None:
        level: str | int
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        frame, depth = inspect.currentframe(), 0
        while frame and (
            depth == 0 or frame.f_code.co_filename == logging.__file__
        ):
            frame = frame.f_back
            depth += 1

        logger.opt(
            depth=depth,
            exception=record.exc_info
        ).log(level, record.getMessage())


def _intercept_stdlib_logging() -> None:
    root = logging.getLogger()
    root.handlers = [InterceptHandler()]
    root.setLevel(settings.log_level)

    for name in _REROUTED_STDLIB_LOGGERS:
        std_logger = logging.getLogger(name)
        std_logger.handlers = []
        std_logger.propagate = True
        std_logger.setLevel(logging.WARNING)


def _add_console_sink() -> None:
    logger.add(
        sink=sys.stderr,
        level=settings.log_level,
        format=LOGGING_FORMAT,
        colorize=True,
        backtrace=True,
        diagnose=False,
    )


def configure_loguru() -> None:
    logger.remove()
    logger.configure(patcher=_patch_record)
    _add_console_sink()
    _intercept_stdlib_logging()
    logger.info(LOGGING_CONFIGURED_LOG_MESSAGE)
