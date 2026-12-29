import random

from django.contrib.auth.models import User
from django.db import models
from django.db.models import Q
from django.utils import timezone


class SchoolClass(models.Model):
    name = models.CharField("Название класса", max_length=20, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


def new_pin():
    return f"{random.SystemRandom().randrange(10000):04d}"


class Student(models.Model):
    school_class = models.ForeignKey(SchoolClass, models.CASCADE, related_name="students", verbose_name="Класс")
    last_name = models.CharField("Фамилия", max_length=60)
    first_name = models.CharField("Имя", max_length=60)
    # Хранится открыто, чтобы учитель мог напомнить ПИН-код ученику.
    pin = models.CharField("ПИН-код", max_length=4, default=new_pin)
    failed_logins = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["last_name", "first_name"]
        constraints = [models.UniqueConstraint(
            fields=["school_class", "last_name", "first_name"], name="unique_student",
            violation_error_message="В этом классе уже есть ученик с такими фамилией и именем.")]

    def __str__(self):
        return f"{self.last_name} {self.first_name}"

    @property
    def is_locked(self):
        return bool(self.locked_until and self.locked_until > timezone.now())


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


class Event(models.Model):
    COPY, CUT, PASTE, TAB, WINDOW, CLOSE = "copy", "cut", "paste", "tab", "window", "close"
    KINDS = [
        (COPY, "Копирование"), (CUT, "Вырезание"), (PASTE, "Вставка"),
        (TAB, "Другая вкладка"), (WINDOW, "Другое окно"), (CLOSE, "Покинул страницу"),
    ]
    AWAY = (TAB, WINDOW, CLOSE)

    uuid = models.UUIDField(unique=True)
    student = models.ForeignKey(Student, models.CASCADE, related_name="events")
    topic = models.ForeignKey(Topic, models.CASCADE, null=True, blank=True)
    task = models.ForeignKey(Task, models.CASCADE, null=True, blank=True)
    kind = models.CharField(max_length=10, choices=KINDS)
    started_at = models.DateTimeField(db_index=True)
    duration = models.FloatField("Длительность, секунд", null=True, blank=True)
    text = models.TextField("Текст", blank=True)
    length = models.PositiveIntegerField("Символов", default=0)
    from_site = models.BooleanField("Скопировано на этом же сайте", default=False)

    class Meta:
        ordering = ["-started_at"]

    @property
    def is_away(self):
        return self.kind in self.AWAY

    @property
    def is_suspicious(self):
        return self.kind == self.PASTE and not self.from_site

    @property
    def duration_text(self):
        if self.duration is None:
            return "не вернулся"
        s = round(self.duration)
        if s < 60:
            return f"{s} с"
        if s < 3600:
            return f"{s // 60} мин {s % 60} с"
        return f"{s // 3600} ч {s % 3600 // 60} мин"
