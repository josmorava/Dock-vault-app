from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class DocVaultUserAdmin(UserAdmin):
    list_display = ("email", "name", "is_admin", "is_staff", "language")
    fieldsets = UserAdmin.fieldsets + (
        (
            "DocVault",
            {
                "fields": (
                    "name",
                    "is_admin",
                    "session_timeout_minutes",
                    "dark_mode_preference",
                    "language",
                )
            },
        ),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (("DocVault", {"fields": ("email", "name")}),)
