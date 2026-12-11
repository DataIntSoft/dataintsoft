from django import forms

from core.validators import validate_uploaded_file

from .models import Attachment, Comment


class CommentForm(forms.ModelForm):
    """Форма добавления комментария к статье."""

    class Meta:
        model = Comment
        fields = ('text',)
        widgets = {
            'text': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': 'Введите комментарий или вопрос к материалу...',
                },
            ),
        }

    def clean_text(self):
        text = self.cleaned_data.get('text', '').strip()
        if len(text) < 3:
            raise forms.ValidationError(
                'Комментарий должен содержать не менее 3 символов.',
            )
        return text


class AttachmentUploadForm(forms.ModelForm):
    """Форма загрузки документа в базу знаний."""

    class Meta:
        model = Attachment
        fields = ('title', 'article', 'file', 'is_public')
        widgets = {
            'title': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Например: Регламент резервного копирования',
                },
            ),
            'article': forms.Select(attrs={'class': 'form-control'}),
            'file': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, articles_qs=None, include_article=True, **kwargs):
        super().__init__(*args, **kwargs)
        if not include_article:
            self.fields.pop('article')
        elif articles_qs is not None:
            self.fields['article'].queryset = articles_qs
            self.fields['article'].required = False
            self.fields['article'].empty_label = 'Без привязки к статье (общий ресурс)'

    def clean_file(self):
        return validate_uploaded_file(self.cleaned_data.get('file'))
