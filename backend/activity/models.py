"""Журнал действий учеников."""
from django.db import models

from courses.models import Task, Topic
from people.models import Student


class Event(models.Model):
    TEACHERS_PATH = "student__school_class__teachers"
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
        db_table = "school_event"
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
