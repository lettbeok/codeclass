"""Чтение классов и учеников."""
from core.models import count_active

from .access import available
from .models import SchoolClass, Student, Teacher


def classes_with_counts(teacher):
    """Классы учителя, в поле n число учеников."""
    return available(SchoolClass.active(), teacher).annotate(
        n=count_active("students")).order_by(*SchoolClass._meta.ordering)      # с Count порядок из Meta не действует


def colleagues(school_class):
    """Учителя, которым ещё можно открыть класс."""
    return Teacher.objects.filter(is_active=True).exclude(classes=school_class).order_by("last_name", "first_name", "username")


def archived_classes(teacher):
    return available(SchoolClass.archived(), teacher).annotate(n=count_active("students")).order_by("-archived_at")


def archived_students(teacher):
    return available(Student.archived(), teacher).select_related("school_class").order_by("-archived_at")
