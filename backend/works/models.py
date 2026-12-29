"""Работы учеников."""
from django.db import models
from django.utils import timezone

from courses.models import Task
from people.models import Student, Teacher


class Result(models.Model):
    """Результат тестов и оценка. Общие поля работы и отдельной сдачи."""
    submitted_at = models.DateTimeField("Сдано", null=True, blank=True)
    passed = models.PositiveIntegerField("Пройдено тестов", default=0)
    total = models.PositiveIntegerField("Всего тестов", default=0)
    # Копия с задачи на момент сдачи: если учитель потом изменит шкалу, старые баллы не исказятся.
    max_score = models.PositiveSmallIntegerField("Максимальный балл", default=10)
    auto_score = models.PositiveSmallIntegerField("Балл автопроверки", null=True, blank=True)
    teacher_score = models.PositiveSmallIntegerField("Балл учителя", null=True, blank=True)
    comment = models.TextField("Комментарий", blank=True)
    checked_at = models.DateTimeField("Проверено", null=True, blank=True)
    checked_by = models.ForeignKey(Teacher, models.SET_NULL, null=True, blank=True, verbose_name="Кто проверил")

    class Meta:
        abstract = True

    @property
    def score(self):
        return self.teacher_score if self.teacher_score is not None else self.auto_score


class Work(Result):
    """Работа ученика над одной задачей: черновик и текущее состояние. Прошлые сдачи лежат в Attempt."""
    TEACHERS_PATH = "student__school_class__teachers"

    student = models.ForeignKey(Student, models.CASCADE, related_name="works", verbose_name="Ученик")
    task = models.ForeignKey(Task, models.CASCADE, related_name="works", verbose_name="Задача")
    code = models.TextField("Код", blank=True)
    opened_at = models.DateTimeField("Открыта", default=timezone.now)
    attempts = models.PositiveIntegerField("Сдач", default=0)

    class Meta:
        db_table = "school_work"
        verbose_name = "Работа"
        verbose_name_plural = "Работы"
        constraints = [models.UniqueConstraint(fields=["student", "task"], name="one_work_per_task")]

    def __str__(self):
        return f"{self.student}: {self.task}"

    @property
    def is_solved(self):
        return bool(self.submitted_at and self.passed == self.total)

    def set_results(self, passed, total):
        """Балл автопроверки: от 1 (ни один тест не пройден) до max_score (пройдены все)."""
        self.passed, self.total = passed, total
        self.auto_score = 1 + ((self.max_score - 1) * passed + total // 2) // total if total else None


class Attempt(Result):
    """Одна сдача. Код не меняется, а оценка остаётся здесь, даже если работу вернули ученику."""
    work = models.ForeignKey(Work, models.CASCADE, related_name="history", verbose_name="Работа")
    number = models.PositiveIntegerField("Номер сдачи")
    code = models.TextField("Код", blank=True)

    class Meta:
        db_table = "school_attempt"
        verbose_name = "Сдача"
        verbose_name_plural = "Сдачи"
        ordering = ["-number"]
        constraints = [models.UniqueConstraint(fields=["work", "number"], name="one_attempt_per_number")]

    def __str__(self):
        return f"{self.work}, сдача {self.number}"
