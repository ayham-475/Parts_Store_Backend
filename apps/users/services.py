from rest_framework.authtoken.models import Token
from .selectors import get_user_by_identifier


def login_service(*, identifier: str, password: str):
    user = get_user_by_identifier(identifier=identifier)

    if user is None:
        return None, None

    # Verify the password!
    if not user.check_password(password):
        return None, None

    token, _ = Token.objects.get_or_create(user=user)
    return user, token

    