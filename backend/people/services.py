"""Правила для учителей, классов и учеников: первый учитель, вход, кто ведёт класс."""
from datetime import timedelta

from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

from core.errors import ServiceError

from .models import Student, Teacher

# ---------- учителя ----------

TEACHER_MAX_FAILED = 10
TEACHER_LOCK_SECONDS = 300


def is_configured():
    return Teacher.objects.exists()


def is_teacher(user):
    return Teacher.objects.filter(pk=user.pk).exists()


def create_first_teacher(form):
    user = form.save(commit=False)
    user.is_superuser = True
    user.save()
    return user


class LoginThrottle:
    """Ограничение попыток входа с одного адреса. Счётчик хранится в памяти процесса."""

    def __init__(self, address):
        self.key = f"teacher-login-{address}"

    @property
    def blocked(self):
        return cache.get(self.key, 0) >= TEACHER_MAX_FAILED

    def fail(self):
        cache.set(self.key, cache.get(self.key, 0) + 1, TEACHER_LOCK_SECONDS)

    def reset(self):
        cache.delete(self.key)


# ---------- учителя класса: главного среди них нет, доступ открывают они сами ----------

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


# ---------- вход ученика по ПИН-коду с защитой от подбора ----------

MAX_FAILED = 5
LOCK_MINUTES = 5
LOCKED = f"Слишком много ошибок. Подождите {LOCK_MINUTES} минут или позовите учителя."


def check_pin(student_id, pin):
    """Возвращает ученика или бросает ServiceError."""
    student, error = _check_pin(student_id, pin)
    if error:    # бросаем после транзакции, иначе счётчик ошибок откатится
        raise ServiceError(error)
    return student


@transaction.atomic
def _check_pin(student_id, pin):
    student = Student.active().filter(pk=student_id).first() if student_id else None
    if student is None:
        return None, "Выберите класс и свою фамилию."
    if student.is_locked:
        return None, LOCKED
    error = ""
    if pin == student.pin:
        student.failed_logins, student.locked_until = 0, None
    else:
        student.failed_logins += 1
        error = "Неверный ПИН-код. Попробуйте ещё раз."
        if student.failed_logins >= MAX_FAILED:
            student.failed_logins = 0
            student.locked_until = timezone.now() + timedelta(minutes=LOCK_MINUTES)
            error = LOCKED
    student.save(update_fields=["failed_logins", "locked_until"])
    return student, error
