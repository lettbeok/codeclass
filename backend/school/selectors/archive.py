"""Чтение архива."""
from django.db.models import Count, Q

from ..models import SchoolClass, Student, Task, Topic
from .access import available


def _count(name):
    """Сколько записей вернётся из архива вместе с родителем."""
    return Count(name, filter=Q(**{f"{name}__archived_at": None}))


def classes(teacher):
    return available(SchoolClass.archived(), teacher).annotate(n=_count("students")).order_by("-archived_at")


def students(teacher):
    return available(Student.archived(), teacher).select_related("school_class").order_by("-archived_at")


def topics():
    return Topic.archived().annotate(n=_count("tasks")).order_by("-archived_at")


def tasks():
    return Task.archived().select_related("topic").order_by("-archived_at")
