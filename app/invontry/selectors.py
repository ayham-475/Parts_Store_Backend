import re

from .models import CustomUser


def get_user_by_identifier(
    *,
    identifier: str,
    include_groups: bool = False,
) -> CustomUser | None:
    cleaned = identifier.strip()
    if not cleaned:
        return None

    queryset = CustomUser.objects.all()
    if include_groups:
        # لتفادي استعلام إضافي (N+1) عند عرض صلاحيات موظف المتجر
        queryset = queryset.prefetch_related("groups")

    if "@" in cleaned:
        return queryset.filter(email=cleaned.lower()).first()

    normalized_phone = re.sub(r"[\s\-]", "", cleaned)
    return queryset.filter(phone=normalized_phone).first()