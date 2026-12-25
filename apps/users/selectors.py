from django.db.models import Q
from .models import CustomUser



def get_user_by_identifier(*, identifier: str) -> CustomUser | None:
    """
    Find a user by either phone number or email.
    Used during login instead of authenticate(phone=...).
    """
    clean_identifier = identifier.strip()
    if not clean_identifier:
        return None

    return CustomUser.objects.filter(
        Q(phone=clean_identifier) | Q(email__iexact=clean_identifier)
    ).first() 