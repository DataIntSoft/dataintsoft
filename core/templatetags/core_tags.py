from django import template

register = template.Library()


@register.simple_tag(takes_context=True)
def query_params(context, **kwargs):
    """Сохраняет текущие GET-параметры с заменой указанных ключей."""
    request = context.get('request')
    if not request:
        return ''
    params = request.GET.copy()
    for key, value in kwargs.items():
        if value is None or value == '':
            params.pop(key, None)
        else:
            params[key] = value
    return params.urlencode()
