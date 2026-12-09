from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Пользователь системы управления знаниями."""

    ROLE_ADMIN = 'admin'
    ROLE_EXPERT = 'expert'
    ROLE_EMPLOYEE = 'employee'
    ROLE_CLIENT = 'client'

    ROLE_CHOICES = (
        (ROLE_ADMIN, 'Администратор'),
        (ROLE_EXPERT, 'Эксперт / Разработчик'),
        (ROLE_EMPLOYEE, 'Сотрудник'),
        (ROLE_CLIENT, 'Корпоративный клиент'),
    )

    role = models.CharField(
        'Роль',
        max_length=20,
        choices=ROLE_CHOICES,
        default=ROLE_CLIENT,
    )
    department = models.CharField(
        'Отдел / организация',
        max_length=150,
        blank=True,
    )
    position = models.CharField(
        'Должность',
        max_length=150,
        blank=True,
    )
    phone = models.CharField(
        'Телефон',
        max_length=30,
        blank=True,
    )
    avatar = models.ImageField(
        'Фото профиля',
        upload_to='avatars/',
        blank=True,
        null=True,
    )
    bio = models.TextField(
        'О себе',
        blank=True,
    )

    class Meta:
        db_table = 'users_user'
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        ordering = ('username',)

    def __str__(self):
        full_name = self.get_full_name()
        if full_name:
            return f'{full_name} ({self.get_role_display()})'
        return f'{self.username} ({self.get_role_display()})'

    @property
    def is_admin_role(self):
        return self.role == self.ROLE_ADMIN or self.is_superuser

    @property
    def is_expert_role(self):
        return self.role == self.ROLE_EXPERT

    @property
    def is_employee_role(self):
        return self.role == self.ROLE_EMPLOYEE

    @property
    def is_client_role(self):
        return self.role == self.ROLE_CLIENT

    def get_display_name(self):
        full_name = self.get_full_name().strip()
        return full_name if full_name else self.username
