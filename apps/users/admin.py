from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ("username", "email", "phone", "is_staff", "is_active")
    search_fields = ("username", "email", "phone")
    readonly_fields = ("id", "updated_at", "date_joined", "last_login")

    fieldsets = UserAdmin.fieldsets + (
        ("بيانات إضافية", {"fields": ("id", "phone", "updated_at")}),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ("بيانات إضافية", {"fields": ("email", "phone")}),
    )

    