from django.contrib.auth.models import update_last_login
from rest_framework_simplejwt.tokens import RefreshToken

from .exceptions import (
    AccountDisabledError,
    DashboardAccessDeniedError,
    InvalidCredentialsError,
)
from .models import CustomUser
from .selectors import get_user_by_identifier


def login_user(
    *,
    identifier: str,
    password: str,
    require_staff: bool = False,
) -> dict:
    """
    التحقق من بيانات الدخول وإصدار JWT Tokens.
    - require_staff=False: دخول المتجر للعملاء (وللموظفين أيضاً إذا أرادوا الشراء).
    - require_staff=True: دخول لوحة إدارة المتجر للموظفين فقط.
    """
    user = get_user_by_identifier(
        identifier=identifier,
        include_groups=require_staff,
    )

    # 1. حماية ضد Timing Attacks: تنفيذ نفس زمن التشفير حتى لو كان الحساب غير موجود
    if user is None:
        CustomUser().set_password(password)
        raise InvalidCredentialsError()

    # 2. التحقق من كلمة المرور قبل فحص حالة الحساب (لمنع كشف الحسابات المسجّلة)
    if not user.check_password(password):
        raise InvalidCredentialsError()

    # 3. التحقق من أن الحساب نشط
    if not user.is_active:
        raise AccountDisabledError()

    # 4. منع العملاء من الدخول إلى نقطة لوحة التحكم
    if require_staff and not user.is_staff:
        raise DashboardAccessDeniedError()

    # 5. تحديث حقل last_login فقط بدون لمس باقي الحقول
    update_last_login(None, user)

    # 6. إصدار التوكنات
    refresh = RefreshToken.for_user(user)

    return {
        "user": user,
        "access": str(refresh.access_token),
        "refresh": str(refresh),
    }