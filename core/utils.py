def resolve_sort(sort_param, sort_map, default_key):
    """Возвращает выбранный ключ сортировки и кортеж полей для order_by."""
    key = sort_param if sort_param in sort_map else default_key
    order_fields = sort_map[key]
    if isinstance(order_fields, str):
        order_fields = (order_fields,)
    return key, order_fields
