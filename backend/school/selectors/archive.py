"""Чтение архива."""
from django.db.models import Count, Q

from ..models import SchoolClass, Student, Task, Topic


def _count(name):
    """Сколько записей вернётся из архива вместе с родителем."""
    return Count(name, filter=Q(**{f"{name}__archived_at": None}))


def classes():
    return SchoolClass.archived().annotate(n=_count("students")).order_by("-archived_at")


def students():
    return Student.archived().select_related("school_class").order_by("-archived_at")


def topics():
    return Topic.archived().annotate(n=_count("tasks")).order_by("-archived_at")


def tasks():
    return Task.archived().select_related("topic").order_by("-archived_at")
