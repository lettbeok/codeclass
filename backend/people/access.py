"""Доступ учителя к данным. Темы и задачи общие, классы со всем содержимым видят только их учителя."""
from django.shortcuts import get_object_or_404

from .auth import get_teacher
from .models import SchoolClass


def available(queryset, teacher):
    """Записи, доступные учителю. На чужую запись сайт отвечает 404, как на несуществующую.
    Путь к учителям класса указан в модели, у общих данных там None. Забыли указать: будет ошибка, а не утечка."""
    path = queryset.model.TEACHERS_PATH
    return queryset.filter(**{path: teacher}) if path else queryset


def find_class(request, pk):
    return get_object_or_404(available(SchoolClass.active(), get_teacher(request)), pk=pk)
