"""Учебные материалы: темы, задачи и тесты к ним."""
from django.db import models
from django.db.models import Q

from .people import SchoolClass


class Topic(models.Model):
    title = models.CharField("Название темы", max_length=150)
    order = models.PositiveIntegerField("Номер по порядку", default=1)
    content = models.TextField("Теория", blank=True)
    classes = models.ManyToManyField(SchoolClass, blank=True, verbose_name="Кому видна тема")
    is_published = models.BooleanField("Показывать ученикам", default=True)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.title

    @staticmethod
    def visible_to(student):
        return Topic.objects.filter(is_published=True).filter(
            Q(classes=None) | Q(classes=student.school_class)).distinct()


class Task(models.Model):
    PRACTICE, GRADED = "practice", "graded"
    KINDS = [(PRACTICE, "Упражнение"), (GRADED, "На оценивание")]

    topic = models.ForeignKey(Topic, models.CASCADE, related_name="tasks")
    kind = models.CharField("Вид задания", max_length=10, choices=KINDS, default=PRACTICE)
    title = models.CharField("Название", max_length=150)
    order = models.PositiveIntegerField("Номер по порядку", default=1)
    statement = models.TextField("Условие")
    starter_code = models.TextField("Начальный код", blank=True)
    criteria = models.TextField("Критерии оценивания", blank=True)
    is_published = models.BooleanField("Показывать ученикам", default=True)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.title

    @property
    def is_graded(self):
        return self.kind == self.GRADED


class TestCase(models.Model):
    task = models.ForeignKey(Task, models.CASCADE, related_name="tests")
    stdin = models.TextField("Входные данные", blank=True)
    expected = models.TextField("Ожидаемый вывод")
    is_hidden = models.BooleanField("Скрытый", default=False)

    class Meta:
        ordering = ["id"]
