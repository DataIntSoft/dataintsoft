import os

from django import forms
from django.conf import settings

from .models import FeedbackMessage


class FeedbackForm(forms.ModelForm):
    """Форма обратной связи с поддержкой прикрепления файла."""

    class Meta:
        model = FeedbackMessage
        fields = (
            'sender_name',
            'sender_email',
            'company',
            'topic',
            'subject',
            'message',
            'attachment',
        )
        widgets = {
            'sender_name': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Иванов Иван Иванович',
                },
            ),
            'sender_email': forms.EmailInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'name@company.ru',
                },
            ),
            'company': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Название организации (необязательно)',
                },
            ),
            'topic': forms.Select(attrs={'class': 'form-control'}),
            'subject': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Краткая тема обращения',
                },
            ),
            'message': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 5,
                    'placeholder': 'Опишите ваш вопрос, предложение или запрос...',
                },
            ),
            'attachment': forms.ClearableFileInput(
                attrs={'class': 'form-control'},
            ),
        }

    def clean_attachment(self):
        uploaded = self.cleaned_data.get('attachment')
        if not uploaded:
            return uploaded

        _, ext = os.path.splitext(uploaded.name)
        ext = ext.lower()
        if ext not in settings.ALLOWED_UPLOAD_EXTENSIONS:
            raise forms.ValidationError(
                'Недопустимый формат файла. Разрешены: '
                + ', '.join(settings.ALLOWED_UPLOAD_EXTENSIONS),
            )

        if uploaded.size > settings.MAX_UPLOAD_SIZE:
            raise forms.ValidationError(
                'Размер файла превышает допустимый лимит (10 МБ).',
            )

        return uploaded
