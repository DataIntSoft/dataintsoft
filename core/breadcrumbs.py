def build_breadcrumbs(*items):
    """Возвращает список шагов для хлебных крошек."""
    if not items:
        return [{'title': 'Главная', 'url': None}]

    trail = [{'title': 'Главная', 'url': '/'}]
    for item in items:
        if isinstance(item, dict):
            trail.append(item)
        else:
            title, url = item
            trail.append({'title': title, 'url': url})
    return trail
