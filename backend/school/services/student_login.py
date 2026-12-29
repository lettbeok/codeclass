"""Вход ученика по ПИН-коду с защитой от подбора."""
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from ..models import Student
from .errors import ServiceError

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
