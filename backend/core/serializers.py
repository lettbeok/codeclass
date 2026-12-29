"""Объекты -> словари для JSON. В таких файлах решается, какие поля вообще уходят в браузер."""
from django.utils import timezone


def moment(value):
    """Время в часовом поясе школы. Фронтенд показывает его как есть, без пересчёта."""
    return timezone.localtime(value).isoformat(timespec="seconds") if value else None


def option(obj):
    """Пункт выпадающего списка: класс, ученик, тема."""
    return {"id": obj.id, "name": str(obj)}


def page(page_obj, serialize):
    return {"items": [serialize(x) for x in page_obj], "number": page_obj.number, "pages": page_obj.paginator.num_pages}
