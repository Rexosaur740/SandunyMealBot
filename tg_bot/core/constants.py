from db.models.user import UserRole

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

CONTINUE_MESSAGE = 'Продолжить'
WAITING_MESSAGE = 'Выберите опцию'
