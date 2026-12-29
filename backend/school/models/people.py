"""Учителя, классы и ученики."""
import random

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from .archive import Archivable


class Teacher(User):
    """Учитель. Логин, пароль и имя хранятся в User, новые поля учителя добавляйте сюда."""

    class Meta:
        verbose_name = "Учитель"
        verbose_name_plural = "Учителя"

    def __str__(self):
        return self.get_full_name() or self.username


class SchoolClass(Archivable):
    name = models.CharField("Название класса", max_length=20)
    # Класс, его учеников и работы видят только эти учителя: selectors/access.py.
    teachers = models.ManyToManyField(Teacher, related_name="classes", verbose_name="Учителя")

    class Meta:
        ordering = ["name"]
        # Имя занято, только пока класс не в архиве: в новом учебном году снова понадобится 7А.
        constraints = [models.UniqueConstraint(
            fields=["name"], condition=models.Q(archived_at=None), name="unique_active_class")]

    def __str__(self):
        return self.name

    def validate_constraints(self, exclude=None):
        """Занятый класс может быть не виден учителю, поэтому называем, у кого просить доступ."""
        try:
            super().validate_constraints(exclude)
        except ValidationError as e:
            same = SchoolClass.active().filter(name=self.name).exclude(pk=self.pk).first()
            names = ", ".join(map(str, same.teachers.all())) if same else ""
            raise ValidationError("Класс с таким названием уже есть." + (f" Его ведёт: {names}." if names else "")) from e


def new_pin():
    return f"{random.SystemRandom().randrange(10000):04d}"


class Student(Archivable):
    PARENT = "school_class"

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
            fields=["school_class", "last_name", "first_name"], condition=models.Q(archived_at=None),
            name="unique_active_student",
            violation_error_message="В этом классе уже есть ученик с такими фамилией и именем.")]

    def __str__(self):
        return f"{self.last_name} {self.first_name}"

    @property
    def is_locked(self):
        return bool(self.locked_until and self.locked_until > timezone.now())
