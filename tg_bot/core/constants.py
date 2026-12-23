from enum import StrEnum


class UserRole(StrEnum):
    ADMIN = 'admin'
    CHEF = 'chef'
    USER = 'user'


USER_ENUM_DEFAULT_LENGTH = 16

DATE_STR_FORMAT = '%d.%m'
ROLES_TRANSCRIPTION = {
    UserRole.ADMIN: 'Администратор',
    UserRole.CHEF: 'Су-шеф',
    UserRole.USER: 'Пользователь'
}

WAITING_CALLBACK = 'waiting'
CHANGE_ROLE_CALLBACK = r'^change_role$'
CHANGE_USER_CALLBACK = 'change_user'
CHOOSE_ROLE_CALLBACK = r'^choose_role:?(?P<text>\w+)?'
DATE_CALLBACK = '{date}'
ADD_ORDER_CALLBACK = 'add_order'
UPDATE_ORDER_CALLBACK = 'update_order'

FORBIDDEN_ERROR_MESSAGE = 'У вас недостаточно прав совершать это действие'

CONTINUE_MESSAGE = 'Продолжить'
WAITING_MESSAGE = 'Выберите опцию'
GET_BACK_MESSAGE = 'Вернуться'

DATABASE_ERROR_MESSAGE_LOG = 'Internal database error.'
USER_HAS_NO_RIGHTS_LOG = 'User has no rights to make action'
