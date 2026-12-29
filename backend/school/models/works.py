"""Работы учеников."""
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone

from .courses import Task
from .people import Student


class Work(models.Model):
    """Работа ученика над одной задачей: черновик, сданное решение и оценка."""
    student = models.ForeignKey(Student, models.CASCADE, related_name="works")
    task = models.ForeignKey(Task, models.CASCADE, related_name="works")
    code = models.TextField(blank=True)
    opened_at = models.DateTimeField(default=timezone.now)
    submitted_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveIntegerField(default=0)
    passed = models.PositiveIntegerField(default=0)
    total = models.PositiveIntegerField(default=0)
    auto_score = models.PositiveSmallIntegerField(null=True, blank=True)
    teacher_score = models.PositiveSmallIntegerField("Балл", null=True, blank=True)
    comment = models.TextField("Комментарий", blank=True)
    checked_at = models.DateTimeField(null=True, blank=True)
    checked_by = models.ForeignKey(User, models.SET_NULL, null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["student", "task"], name="one_work_per_task")]

    @property
    def score(self):
        return self.teacher_score if self.teacher_score is not None else self.auto_score

    @property
    def is_solved(self):
        return bool(self.submitted_at and self.passed == self.total)

    def set_results(self, passed, total):
        """Балл автопроверки: от 1 (ни один тест не пройден) до 10 (пройдены все)."""
        self.passed, self.total = passed, total
        self.auto_score = 1 + (9 * passed + total // 2) // total if total else None
