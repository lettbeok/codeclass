"""Таблицы уже созданы миграциями school. Здесь приложение только становится их владельцем: SQL не выполняется."""
import django.contrib.auth.models
import django.db.models.deletion
import django.db.models.functions.text
import people.models
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("school", "0007_class_order"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(state_operations=[
            migrations.CreateModel(
                name="Teacher",
                fields=[
                    (
                        "user_ptr",
                        models.OneToOneField(
                            auto_created=True,
                            on_delete=django.db.models.deletion.CASCADE,
                            parent_link=True,
                            primary_key=True,
                            serialize=False,
                            to=settings.AUTH_USER_MODEL,
                        ),
                    ),
                ],
                options={
                    "verbose_name": "Учитель",
                    "verbose_name_plural": "Учителя",
                    "db_table": "school_teacher",
                },
                bases=("auth.user",),
                managers=[
                    ("objects", django.contrib.auth.models.UserManager()),
                ],
            ),
            migrations.CreateModel(
                name="SchoolClass",
                fields=[
                    (
                        "id",
                        models.BigAutoField(
                            auto_created=True,
                            primary_key=True,
                            serialize=False,
                            verbose_name="ID",
                        ),
                    ),
                    (
                        "archived_at",
                        models.DateTimeField(
                            blank=True, null=True, verbose_name="В архиве с"
                        ),
                    ),
                    (
                        "name",
                        models.CharField(max_length=20, verbose_name="Название класса"),
                    ),
                    (
                        "teachers",
                        models.ManyToManyField(
                            related_name="classes",
                            to="people.teacher",
                            verbose_name="Учителя",
                        ),
                    ),
                ],
                options={
                    "db_table": "school_schoolclass",
                    "ordering": [django.db.models.functions.text.Length("name"), "name"],
                },
            ),
            migrations.CreateModel(
                name="Student",
                fields=[
                    (
                        "id",
                        models.BigAutoField(
                            auto_created=True,
                            primary_key=True,
                            serialize=False,
                            verbose_name="ID",
                        ),
                    ),
                    (
                        "archived_at",
                        models.DateTimeField(
                            blank=True, null=True, verbose_name="В архиве с"
                        ),
                    ),
                    ("last_name", models.CharField(max_length=60, verbose_name="Фамилия")),
                    ("first_name", models.CharField(max_length=60, verbose_name="Имя")),
                    (
                        "pin",
                        models.CharField(
                            default=people.models.new_pin,
                            max_length=4,
                            verbose_name="ПИН-код",
                        ),
                    ),
                    ("failed_logins", models.PositiveSmallIntegerField(default=0)),
                    ("locked_until", models.DateTimeField(blank=True, null=True)),
                    (
                        "school_class",
                        models.ForeignKey(
                            on_delete=django.db.models.deletion.CASCADE,
                            related_name="students",
                            to="people.schoolclass",
                            verbose_name="Класс",
                        ),
                    ),
                ],
                options={
                    "db_table": "school_student",
                    "ordering": ["last_name", "first_name"],
                    "constraints": [
                        models.UniqueConstraint(
                            condition=models.Q(("archived_at", None)),
                            fields=("school_class", "last_name", "first_name"),
                            name="unique_active_student",
                            violation_error_message="В этом классе уже есть ученик с такими фамилией и именем.",
                        )
                    ],
                },
            ),
            migrations.AddConstraint(
                model_name="schoolclass",
                constraint=models.UniqueConstraint(
                    condition=models.Q(("archived_at", None)),
                    fields=("name",),
                    name="unique_active_class",
                ),
            ),
        ]),
    ]
