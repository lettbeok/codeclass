"""Учителя, классы и ученики."""
import random

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Length
from django.utils import timezone

from core.models import Archivable


class Teacher(User):
    """Учитель. Логин, пароль и имя хранятся в User, новые поля учителя добавляйте сюда."""

    class Meta:
        db_table = "school_teacher"
        verbose_name = "Учитель"
        verbose_name_plural = "Учителя"

    def __str__(self):
        return self.get_full_name() or self.username


class SchoolClass(Archivable):
    """Название собирается из цифры и буквы. У старых классов оно может быть любым: раньше его писали вручную."""
    TEACHERS_PATH = "teachers"      # access.available: как дойти до учителей, которым видна запись
    GRADES = range(1, 12)
    LETTERS = "ABCDEFGHIJKL"
    LOOKALIKES = str.maketrans("АВСЕНК", "ABCEHK")      # русские буквы, на вид такие же, как английские

    name = models.CharField("Название класса", max_length=20)
    # Класс, его учеников и работы видят только эти учителя: access.py.
    teachers = models.ManyToManyField(Teacher, related_name="classes", verbose_name="Учителя")

    class Meta:
        db_table = "school_schoolclass"
        verbose_name = "Класс"
        verbose_name_plural = "Классы"
        ordering = [Length("name"), "name"]      # 7А раньше, чем 10А
        # Имя занято, только пока класс не в архиве: в новом учебном году снова понадобится 7А.
        constraints = [models.UniqueConstraint(
            fields=["name"], condition=models.Q(archived_at=None), name="unique_active_class")]

    def __str__(self):
        return self.name

    def validate_constraints(self, exclude=None):
        """Занятый класс может быть не виден учителю, поэтому называем, у кого просить доступ.
        Старый класс 7А с русской буквой и новый 7A на вид одинаковы, поэтому тоже считаются одним."""
        def look(school_class):
            return school_class.name.translate(self.LOOKALIKES)

        for same in SchoolClass.active().exclude(pk=self.pk):
            if look(same) == look(self):
                names = ", ".join(map(str, same.teachers.all()))
                raise ValidationError("Класс с таким названием уже есть." + (f" Его ведёт: {names}." if names else ""))
        super().validate_constraints(exclude)


def new_pin():
    return f"{random.SystemRandom().randrange(10000):04d}"


class Student(Archivable):
    PARENT = "school_class"
    TEACHERS_PATH = "school_class__teachers"

    school_class = models.ForeignKey(SchoolClass, models.CASCADE, related_name="students", verbose_name="Класс")
    last_name = models.CharField("Фамилия", max_length=60)
    first_name = models.CharField("Имя", max_length=60)
    # Хранится открыто, чтобы учитель мог напомнить ПИН-код ученику.
    pin = models.CharField("ПИН-код", max_length=4, default=new_pin)
    failed_logins = models.PositiveSmallIntegerField("Ошибок входа подряд", default=0)
    locked_until = models.DateTimeField("Вход закрыт до", null=True, blank=True)

    class Meta:
        db_table = "school_student"
        verbose_name = "Ученик"
        verbose_name_plural = "Ученики"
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
