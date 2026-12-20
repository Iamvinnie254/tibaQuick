from django.contrib import admin

from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "role",
        "phone_number",
        "phone_verified",
        "created_at",
    )

    list_filter = (
        "role",
        "phone_verified",
        "created_at",
    )

    search_fields = (
        "user__username",
        "user__email",
        "phone_number",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )
