"""Работы учеников."""
from django.db import models
from django.utils import timezone

from courses.models import Task
from people.models import Student, Teacher


class Result(models.Model):
    """Результат тестов и оценка. Общие поля работы и отдельной сдачи."""
    submitted_at = models.DateTimeField(null=True, blank=True)
    passed = models.PositiveIntegerField(default=0)
    total = models.PositiveIntegerField(default=0)
    # Копия с задачи на момент сдачи: если учитель потом изменит шкалу, старые баллы не исказятся.
    max_score = models.PositiveSmallIntegerField(default=10)
    auto_score = models.PositiveSmallIntegerField(null=True, blank=True)
    teacher_score = models.PositiveSmallIntegerField("Балл", null=True, blank=True)
    comment = models.TextField("Комментарий", blank=True)
    checked_at = models.DateTimeField(null=True, blank=True)
    checked_by = models.ForeignKey(Teacher, models.SET_NULL, null=True, blank=True)

    class Meta:
        abstract = True

    @property
    def score(self):
        return self.teacher_score if self.teacher_score is not None else self.auto_score


class Work(Result):
    """Работа ученика над одной задачей: черновик и текущее состояние. Прошлые сдачи лежат в Attempt."""
    TEACHERS_PATH = "student__school_class__teachers"

    student = models.ForeignKey(Student, models.CASCADE, related_name="works")
    task = models.ForeignKey(Task, models.CASCADE, related_name="works")
    code = models.TextField(blank=True)
    opened_at = models.DateTimeField(default=timezone.now)
    attempts = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "school_work"
        constraints = [models.UniqueConstraint(fields=["student", "task"], name="one_work_per_task")]

    @property
    def is_solved(self):
        return bool(self.submitted_at and self.passed == self.total)

    def set_results(self, passed, total):
        """Балл автопроверки: от 1 (ни один тест не пройден) до max_score (пройдены все)."""
        self.passed, self.total = passed, total
        self.auto_score = 1 + ((self.max_score - 1) * passed + total // 2) // total if total else None


class Attempt(Result):
    """Одна сдача. Код не меняется, а оценка остаётся здесь, даже если работу вернули ученику."""
    work = models.ForeignKey(Work, models.CASCADE, related_name="history")
    number = models.PositiveIntegerField()
    code = models.TextField(blank=True)

    class Meta:
        db_table = "school_attempt"
        ordering = ["-number"]
        constraints = [models.UniqueConstraint(fields=["work", "number"], name="one_attempt_per_number")]
