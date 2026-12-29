"""Общее для таблиц всех приложений."""
from django.db import models
from django.db.models import Count, Q
from django.utils import timezone


class Archivable(models.Model):
    """Запись убирают в архив, поэтому работы и баллы учеников не пропадают.
    Возвращает из архива services.restore."""
    PARENT = None       # вместе с этой записью в архиве оказывается и сама запись

    archived_at = models.DateTimeField("В архиве с", null=True, blank=True)

    class Meta:
        abstract = True

    @classmethod
    def _with_active_parent(cls):
        return cls.objects.filter(**{f"{cls.PARENT}__archived_at": None}) if cls.PARENT else cls.objects.all()

    @classmethod
    def active(cls):
        """Записи, которых нет в архиве ни самих по себе, ни вместе с родителем."""
        return cls._with_active_parent().filter(archived_at=None)

    @classmethod
    def archived(cls):
        """То, что можно вернуть. Задачи архивной темы и ученики архивного класса вернутся вместе с ними."""
        return cls._with_active_parent().exclude(archived_at=None)

    @property
    def is_archived(self):
        return bool(self.archived_at or (self.PARENT and getattr(self, self.PARENT).archived_at))

    def archive(self):
        self.archived_at = timezone.now()
        self.save(update_fields=["archived_at"])


def count_active(name):
    """Для annotate: сколько связанных записей не в архиве."""
    return Count(name, filter=Q(**{f"{name}__archived_at": None}))
