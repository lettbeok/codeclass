"""Таблицы уже созданы миграциями school. Здесь приложение только становится их владельцем: SQL не выполняется."""
import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("school", "0007_class_order"),
        ("people", "0001_initial"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(state_operations=[
            migrations.CreateModel(
                name="Task",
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
                        "kind",
                        models.CharField(
                            choices=[
                                ("practice", "Упражнение"),
                                ("graded", "На оценивание"),
                            ],
                            default="practice",
                            max_length=10,
                            verbose_name="Вид задания",
                        ),
                    ),
                    ("title", models.CharField(max_length=150, verbose_name="Название")),
                    (
                        "order",
                        models.PositiveIntegerField(
                            default=1, verbose_name="Номер по порядку"
                        ),
                    ),
                    ("statement", models.TextField(verbose_name="Условие")),
                    (
                        "starter_code",
                        models.TextField(blank=True, verbose_name="Начальный код"),
                    ),
                    (
                        "criteria",
                        models.TextField(blank=True, verbose_name="Критерии оценивания"),
                    ),
                    (
                        "max_score",
                        models.PositiveSmallIntegerField(
                            default=10,
                            validators=[
                                django.core.validators.MinValueValidator(2),
                                django.core.validators.MaxValueValidator(100),
                            ],
                            verbose_name="Максимальный балл",
                        ),
                    ),
                    (
                        "is_published",
                        models.BooleanField(
                            default=True, verbose_name="Показывать ученикам"
                        ),
                    ),
                ],
                options={
                    "db_table": "school_task",
                    "ordering": ["order", "id"],
                },
            ),
            migrations.CreateModel(
                name="TestCase",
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
                    ("stdin", models.TextField(blank=True, verbose_name="Входные данные")),
                    ("expected", models.TextField(verbose_name="Ожидаемый вывод")),
                    (
                        "is_hidden",
                        models.BooleanField(default=False, verbose_name="Скрытый"),
                    ),
                    (
                        "task",
                        models.ForeignKey(
                            on_delete=django.db.models.deletion.CASCADE,
                            related_name="tests",
                            to="courses.task",
                        ),
                    ),
                ],
                options={
                    "db_table": "school_testcase",
                    "ordering": ["id"],
                },
            ),
            migrations.CreateModel(
                name="Topic",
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
                        "title",
                        models.CharField(max_length=150, verbose_name="Название темы"),
                    ),
                    (
                        "order",
                        models.PositiveIntegerField(
                            default=1, verbose_name="Номер по порядку"
                        ),
                    ),
                    ("content", models.TextField(blank=True, verbose_name="Теория")),
                    (
                        "is_published",
                        models.BooleanField(
                            default=True, verbose_name="Показывать ученикам"
                        ),
                    ),
                    (
                        "classes",
                        models.ManyToManyField(
                            blank=True,
                            to="people.schoolclass",
                            verbose_name="Кому видна тема",
                        ),
                    ),
                ],
                options={
                    "db_table": "school_topic",
                    "ordering": ["order", "id"],
                },
            ),
            migrations.AddField(
                model_name="task",
                name="topic",
                field=models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="tasks",
                    to="courses.topic",
                ),
            ),
        ]),
    ]
