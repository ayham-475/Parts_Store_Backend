class UserDomainError(Exception):
    default_message = "حدث خطأ أثناء العملية."

    def __init__(self, message: str | None = None):
        self.message = message or self.default_message
        super().__init__(self.message)


class InvalidCredentialsError(UserDomainError):
    default_message = "بيانات الدخول غير صحيحة."


class AccountDisabledError(UserDomainError):
    default_message = "هذا الحساب معطّل. يرجى التواصل مع الدعم الفني."


class DashboardAccessDeniedError(UserDomainError):
    default_message = "ليس لديك صلاحية الدخول إلى لوحة التحكم."