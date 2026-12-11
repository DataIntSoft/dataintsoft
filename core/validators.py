import os

from django import forms
from django.conf import settings


def validate_uploaded_file(uploaded):
    """Проверяет расширение и размер загружаемого файла."""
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
