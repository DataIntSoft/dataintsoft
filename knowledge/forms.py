from django import forms

from core.validators import validate_uploaded_file

from .models import Article, Attachment, Comment, Tag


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
                    'placeholder': (
                        'Введите комментарий или вопрос к материалу...'
                    ),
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
                    'placeholder': (
                        'Например: Регламент резервного копирования'
                    ),
                },
            ),
            'article': forms.Select(attrs={'class': 'form-control'}),
            'file': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

    def __init__(
        self, *args, articles_qs=None, include_article=True, **kwargs,
    ):
        super().__init__(*args, **kwargs)
        if not include_article:
            self.fields.pop('article')
        elif articles_qs is not None:
            self.fields['article'].queryset = articles_qs
            self.fields['article'].required = False
            self.fields['article'].empty_label = (
                'Без привязки к статье (общий ресурс)'
            )

    def clean_file(self):
        return validate_uploaded_file(self.cleaned_data.get('file'))


class ArticleForm(forms.ModelForm):
    """Форма создания и редактирования статьи в личном кабинете."""

    change_note = forms.CharField(
        label='Комментарий к версии',
        max_length=255,
        required=False,
        widget=forms.TextInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Кратко опишите внесённые изменения...',
            },
        ),
    )
    attachment_title = forms.CharField(
        label='Название прикрепляемого файла',
        max_length=200,
        required=False,
        widget=forms.TextInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Необязательно (подставится имя файла)',
            },
        ),
    )
    attachment_file = forms.FileField(
        label='Прикрепить файл к статье',
        required=False,
        widget=forms.ClearableFileInput(attrs={'class': 'form-control'}),
    )

    class Meta:
        model = Article
        fields = (
            'title',
            'category',
            'industry',
            'product',
            'tags',
            'summary',
            'content',
            'status',
            'access_level',
        )
        widgets = {
            'title': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Заголовок статьи или регламента',
                },
            ),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'industry': forms.Select(attrs={'class': 'form-control'}),
            'product': forms.Select(attrs={'class': 'form-control'}),
            'tags': forms.CheckboxSelectMultiple(),
            'summary': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': 'Краткое описание содержания...',
                },
            ),
            'content': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 10,
                    'placeholder': 'Основной текст статьи...',
                },
            ),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'access_level': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['industry'].required = False
        self.fields['industry'].empty_label = 'Не выбрана'
        self.fields['product'].required = False
        self.fields['product'].empty_label = 'Не привязан'
        self.fields['tags'].queryset = Tag.objects.all()

    def clean_attachment_file(self):
        return validate_uploaded_file(self.cleaned_data.get('attachment_file'))
