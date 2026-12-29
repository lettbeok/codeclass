"""Жизненный цикл работы: черновик -> сдана -> проверена учителем (или возвращена ученику)."""
from django.db import transaction
from django.utils import timezone

from core.errors import ServiceError

from .checking import compare
from .models import Attempt, Work

MAX_CODE = 100_000


class AlreadySubmitted(ServiceError):
    pass


class NotReviewable(ServiceError):
    pass


def clean_code(value):
    return str(value or "")[:MAX_CODE]


def open_work(student, task):
    return Work.objects.get_or_create(student=student, task=task, defaults={"code": task.starter_code})[0]


def save_draft(student, task, code):
    """False, если сохранять некуда: задачу не открывали или работа на оценивание уже сдана."""
    works = Work.objects.filter(student=student, task=task)
    if task.is_graded:
        works = works.filter(submitted_at=None)
    return bool(works.update(code=clean_code(code)))


@transaction.atomic
def submit(student, task, code, outputs):
    work, _ = Work.objects.get_or_create(student=student, task=task)
    if task.is_graded and work.submitted_at:
        raise AlreadySubmitted("Эта работа уже сдана.")
    results = compare(task.tests.all(), outputs)
    work.code = clean_code(code)
    work.submitted_at = timezone.now()
    work.attempts += 1
    work.max_score = task.max_score
    _apply(work, results)
    work.save()
    Attempt.objects.create(
        work=work, number=work.attempts, code=work.code, submitted_at=work.submitted_at, max_score=work.max_score,
        passed=work.passed, total=work.total, auto_score=work.auto_score)
    return work, results


@transaction.atomic
def recheck(work, outputs):
    """Новый результат тестов, полученный в браузере учителя: такой результат ученик подделать не может."""
    results = compare(work.task.tests.all(), outputs, reveal=True)
    before = (work.passed, work.total)
    _apply(work, results)
    _save(work, "passed", "total", "auto_score")
    return results, before != (work.passed, work.total)


@transaction.atomic
def review(work, teacher, score, comment):
    if not (work.submitted_at and work.task.is_graded):
        raise NotReviewable("Эту работу нельзя оценить: она не сдана.")
    work.teacher_score, work.comment = score, comment
    work.checked_at, work.checked_by = timezone.now(), teacher
    _save(work, "teacher_score", "comment", "checked_at", "checked_by")


def return_to_student(work):
    """Код остаётся, результаты и балл сбрасываются. В истории сдач (Attempt) они сохраняются."""
    Work.objects.filter(pk=work.pk).update(
        submitted_at=None, passed=0, total=0, auto_score=None,
        teacher_score=None, checked_at=None, checked_by=None)


def _save(work, *fields):
    """Сохраняет поля в работе и в её последней сдаче.
    Код упражнения мог измениться после сдачи, тогда результат относится уже не к ней."""
    work.save(update_fields=fields)
    work.history.filter(number=work.attempts, code=work.code).update(**{name: getattr(work, name) for name in fields})


def _apply(work, results):
    work.set_results(sum(r["ok"] for r in results), len(results))
