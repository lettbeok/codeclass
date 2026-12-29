"""Учётные записи учителей."""
from django.core.cache import cache
from django.db import transaction

from ..models import Teacher
from .demo import create_demo

MAX_FAILED = 10
LOCK_SECONDS = 300


def is_configured():
    return Teacher.objects.exists()


def is_teacher(user):
    return Teacher.objects.filter(pk=user.pk).exists()


@transaction.atomic
def create_first_teacher(form):
    user = form.save(commit=False)
    user.is_superuser = True
    user.save()
    create_demo()
    return user


class LoginThrottle:
    """Ограничение попыток входа с одного адреса. Счётчик хранится в памяти процесса."""

    def __init__(self, address):
        self.key = f"teacher-login-{address}"

    @property
    def blocked(self):
        return cache.get(self.key, 0) >= MAX_FAILED

    def fail(self):
        cache.set(self.key, cache.get(self.key, 0) + 1, LOCK_SECONDS)

    def reset(self):
        cache.delete(self.key)
