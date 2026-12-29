"""Кому из учителей что видно. Темы и задачи общие, классы со всем содержимым видят только их учителя."""
from ..models import Event, SchoolClass, Student, Task, Teacher, Topic, Work

# Путь от записи к учителям её класса. None: запись общая. Новую модель добавьте сюда, иначе будет KeyError.
TEACHERS = {
    SchoolClass: "teachers",
    Student: "school_class__teachers",
    Work: "student__school_class__teachers",
    Event: "student__school_class__teachers",
    Topic: None,
    Task: None,
}


def available(queryset, teacher):
    """Записи, доступные учителю. На чужую запись сайт отвечает 404, как на несуществующую."""
    path = TEACHERS[queryset.model]
    return queryset.filter(**{path: teacher}) if path else queryset


def colleagues(school_class):
    """Учителя, которым ещё можно открыть класс."""
    return Teacher.objects.filter(is_active=True).exclude(classes=school_class).order_by("last_name", "first_name", "username")
