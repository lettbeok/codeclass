"""Поиск темы и задачи с проверкой, можно ли их открыть."""
from django.shortcuts import get_object_or_404

from people.auth import get_student, get_teacher

from . import selectors
from .models import Task, Topic


def find_topic(request, pk):
    """(тема, ученик). У учителя в режиме просмотра ученик None, без входа оба None."""
    student = get_student(request)
    if student:
        return get_object_or_404(selectors.visible_topics(student), pk=pk), student
    if get_teacher(request):
        return get_object_or_404(Topic, pk=pk), None
    return None, None


def find_task(request, pk):
    student = get_student(request)
    if student:
        return get_object_or_404(selectors.visible_tasks(student).select_related("topic"), pk=pk), student
    if get_teacher(request):
        return get_object_or_404(Task.objects.select_related("topic"), pk=pk), None
    return None, None
