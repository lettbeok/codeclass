def class_option(obj):
    """Класс у темы. Архивный подписан: иначе непонятно, почему тему никто не видит."""
    return {"id": obj.id, "name": f"{obj} (в архиве)" if obj.is_archived else str(obj)}


def student(obj):
    return {"id": obj.id, "name": str(obj), "school_class": str(obj.school_class)}


def teacher(obj):
    return {"name": str(obj), "username": obj.username}
