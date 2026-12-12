import os

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from core.models import FeedbackMessage
from core.validators import validate_uploaded_file

from .models import User


class LoginForm(AuthenticationForm):
    """Форма входа пользователя в систему."""

    username = forms.CharField(
        label='Логин',
        widget=forms.TextInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Введите логин',
                'autofocus': True,
            },
        ),
    )
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Введите пароль',
            },
        ),
    )


class RegisterForm(UserCreationForm):
    """Форма регистрации нового пользователя с ролью клиента."""

    email = forms.EmailField(label='Электронная почта', required=True)
    first_name = forms.CharField(label='Имя', max_length=150, required=True)
    last_name = forms.CharField(label='Фамилия', max_length=150, required=True)

    class Meta:
        model = User
        fields = (
            'username',
            'email',
            'first_name',
            'last_name',
            'department',
            'position',
            'phone',
            'password1',
            'password2',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-control')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                'Пользователь с таким адресом электронной почты уже зарегистрирован.',
            )
        return email


class ProfileUpdateForm(forms.ModelForm):
    """Форма редактирования профиля и загрузки фото в личном кабинете."""

    class Meta:
        model = User
        fields = (
            'first_name',
            'last_name',
            'email',
            'department',
            'position',
            'phone',
            'bio',
            'avatar',
        )
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3}),
            'avatar': forms.ClearableFileInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-control')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if (
            User.objects.filter(email__iexact=email)
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            raise forms.ValidationError(
                'Этот адрес электронной почты уже используется.',
            )
        return email

    def clean_avatar(self):
        avatar = self.cleaned_data.get('avatar')
        if not avatar or not hasattr(avatar, 'name'):
            return avatar
        _, ext = os.path.splitext(avatar.name)
        if ext.lower() not in ('.png', '.jpg', '.jpeg', '.gif', '.webp'):
            raise forms.ValidationError(
                'Допустимы изображения форматов PNG, JPG, GIF или WEBP.',
            )
        if getattr(avatar, 'size', 0) > 5 * 1024 * 1024:
            raise forms.ValidationError(
                'Размер изображения не должен превышать 5 МБ.',
            )
        return avatar


class KnowledgeRequestForm(forms.ModelForm):
    """Форма подачи запроса на материалы или консультацию из кабинета."""

    class Meta:
        model = FeedbackMessage
        fields = ('topic', 'subject', 'message', 'attachment')
        widgets = {
            'topic': forms.Select(attrs={'class': 'form-control'}),
            'subject': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Тема запроса (например: инструкция по ETL)',
                },
            ),
            'message': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 4,
                    'placeholder': 'Опишите, какой материал или помощь требуется...',
                },
            ),
            'attachment': forms.ClearableFileInput(
                attrs={'class': 'form-control'},
            ),
        }

    def clean_attachment(self):
        return validate_uploaded_file(self.cleaned_data.get('attachment'))
