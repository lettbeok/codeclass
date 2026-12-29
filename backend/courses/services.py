"""Первый запуск сайта."""
from django.db import transaction

from people.services import create_first_teacher

from .demo import create_demo


@transaction.atomic
def first_run(form):
    """Создаёт первого учителя и тему с примерами."""
    teacher = create_first_teacher(form)
    create_demo()
    return teacher
