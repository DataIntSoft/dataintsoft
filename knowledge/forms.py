from django import forms

from .models import Comment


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
