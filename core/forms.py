from django import forms

from .models import FeedbackMessage
from .validators import validate_uploaded_file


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
                    'placeholder': (
                        'Опишите ваш вопрос, предложение или запрос...'
                    ),
                },
            ),
            'attachment': forms.ClearableFileInput(
                attrs={'class': 'form-control'},
            ),
        }

    def clean_attachment(self):
        return validate_uploaded_file(self.cleaned_data.get('attachment'))
