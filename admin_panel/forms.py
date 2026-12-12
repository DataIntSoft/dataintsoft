from django import forms

from knowledge.models import Category, Industry, SoftwareProduct, Tag


class StyledModelForm(forms.ModelForm):
    """Базовый класс форм админ-панели с единым оформлением полей."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if not isinstance(field.widget, forms.CheckboxSelectMultiple):
                field.widget.attrs.setdefault('class', 'form-control')


class IndustryForm(StyledModelForm):
    """Форма создания и редактирования отрасли."""

    class Meta:
        model = Industry
        fields = ('name', 'description', 'sort_order')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 2}),
        }


class CategoryForm(StyledModelForm):
    """Форма создания и редактирования категории знаний."""

    class Meta:
        model = Category
        fields = ('name', 'parent', 'description', 'sort_order')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['parent'].required = False
        self.fields['parent'].empty_label = 'Нет (корневая категория)'
        if self.instance and self.instance.pk:
            self.fields['parent'].queryset = Category.objects.exclude(
                pk=self.instance.pk,
            )


class TagForm(StyledModelForm):
    """Форма создания и редактирования тега."""

    class Meta:
        model = Tag
        fields = ('name',)


class SoftwareProductForm(StyledModelForm):
    """Форма добавления и редактирования программного продукта."""

    class Meta:
        model = SoftwareProduct
        fields = (
            'name',
            'product_type',
            'vendor',
            'version',
            'status',
            'industries',
            'short_description',
            'description',
        )
        widgets = {
            'industries': forms.CheckboxSelectMultiple(),
            'description': forms.Textarea(attrs={'rows': 3}),
        }
