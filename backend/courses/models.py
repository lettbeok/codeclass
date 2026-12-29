"""Учебные материалы: темы, задачи и тесты к ним."""
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from core.models import Archivable
from people.models import SchoolClass


class Topic(Archivable):
    TEACHERS_PATH = None        # темы и задачи общие для всех учителей

    title = models.CharField("Название темы", max_length=150)
    order = models.PositiveIntegerField("Номер по порядку", default=1)
    content = models.TextField("Теория", blank=True)
    classes = models.ManyToManyField(SchoolClass, blank=True, verbose_name="Кому видна тема")
    is_published = models.BooleanField("Показывать ученикам", default=True)

    class Meta:
        db_table = "school_topic"
        verbose_name = "Тема"
        verbose_name_plural = "Темы"
        ordering = ["order", "id"]

    def __str__(self):
        return self.title

    @staticmethod
    def visible_to(student):
        return Topic.active().filter(is_published=True).filter(
            Q(classes=None) | Q(classes=student.school_class)).distinct()


class Task(Archivable):
    PARENT = "topic"
    TEACHERS_PATH = None
    PRACTICE, GRADED = "practice", "graded"
    KINDS = [(PRACTICE, "Упражнение"), (GRADED, "На оценивание")]

    topic = models.ForeignKey(Topic, models.CASCADE, related_name="tasks", verbose_name="Тема")
    kind = models.CharField("Вид задания", max_length=10, choices=KINDS, default=PRACTICE)
    title = models.CharField("Название", max_length=150)
    order = models.PositiveIntegerField("Номер по порядку", default=1)
    statement = models.TextField("Условие")
    starter_code = models.TextField("Начальный код", blank=True)
    criteria = models.TextField("Критерии оценивания", blank=True)
    max_score = models.PositiveSmallIntegerField(
        "Максимальный балл", default=10, validators=[MinValueValidator(2), MaxValueValidator(100)])
    is_published = models.BooleanField("Показывать ученикам", default=True)

    class Meta:
        db_table = "school_task"
        verbose_name = "Задача"
        verbose_name_plural = "Задачи"
        ordering = ["order", "id"]

    def __str__(self):
        return self.title

    @property
    def is_graded(self):
        return self.kind == self.GRADED


class TestCase(models.Model):
    task = models.ForeignKey(Task, models.CASCADE, related_name="tests", verbose_name="Задача")
    stdin = models.TextField("Входные данные", blank=True)
    expected = models.TextField("Ожидаемый вывод")
    is_hidden = models.BooleanField("Скрытый", default=False)

    class Meta:
        db_table = "school_testcase"
        verbose_name = "Тест"
        verbose_name_plural = "Тесты"
        ordering = ["id"]

    def __str__(self):
        return f"Тест {self.pk}: {self.task}"
