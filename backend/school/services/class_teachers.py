"""Учителя класса. Доступ открывают сами учителя: главного среди них нет."""
from django.db import transaction

from .errors import ServiceError


@transaction.atomic
def create_class(form, teacher):
    school_class = form.save()
    school_class.teachers.add(teacher)
    return school_class


@transaction.atomic
def remove_teacher(school_class, teacher):
    """Последнего учителя убрать нельзя: класс стал бы никому не виден."""
    if not school_class.teachers.filter(is_active=True).exclude(pk=teacher.pk).exists():
        raise ServiceError("Это единственный учитель класса. Сначала добавьте другого.")
    school_class.teachers.remove(teacher)
