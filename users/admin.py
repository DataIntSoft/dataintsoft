from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = (
        'username',
        'email',
        'first_name',
        'last_name',
        'role',
        'department',
        'is_active',
    )
    list_filter = ('role', 'is_active', 'is_staff')
    search_fields = (
        'username',
        'email',
        'first_name',
        'last_name',
        'department',
    )
    fieldsets = UserAdmin.fieldsets + (
        (
            'Профиль DataIntSoft',
            {
                'fields': (
                    'role',
                    'department',
                    'position',
                    'phone',
                    'avatar',
                    'bio',
                ),
            },
        ),
    )
