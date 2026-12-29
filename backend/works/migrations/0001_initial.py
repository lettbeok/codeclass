"""Таблицы уже созданы миграциями school. Здесь приложение только становится их владельцем: SQL не выполняется."""
import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("school", "0007_class_order"),
        ("courses", "0001_initial"),
        ("people", "0001_initial"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(state_operations=[
            migrations.CreateModel(
                name="Work",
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
                    ("submitted_at", models.DateTimeField(blank=True, null=True)),
                    ("passed", models.PositiveIntegerField(default=0)),
                    ("total", models.PositiveIntegerField(default=0)),
                    ("max_score", models.PositiveSmallIntegerField(default=10)),
                    ("auto_score", models.PositiveSmallIntegerField(blank=True, null=True)),
                    (
                        "teacher_score",
                        models.PositiveSmallIntegerField(
                            blank=True, null=True, verbose_name="Балл"
                        ),
                    ),
                    ("comment", models.TextField(blank=True, verbose_name="Комментарий")),
                    ("checked_at", models.DateTimeField(blank=True, null=True)),
                    ("code", models.TextField(blank=True)),
                    ("opened_at", models.DateTimeField(default=django.utils.timezone.now)),
                    ("attempts", models.PositiveIntegerField(default=0)),
                    (
                        "checked_by",
                        models.ForeignKey(
                            blank=True,
                            null=True,
                            on_delete=django.db.models.deletion.SET_NULL,
                            to="people.teacher",
                        ),
                    ),
                    (
                        "student",
                        models.ForeignKey(
                            on_delete=django.db.models.deletion.CASCADE,
                            related_name="works",
                            to="people.student",
                        ),
                    ),
                    (
                        "task",
                        models.ForeignKey(
                            on_delete=django.db.models.deletion.CASCADE,
                            related_name="works",
                            to="courses.task",
                        ),
                    ),
                ],
                options={
                    "db_table": "school_work",
                },
            ),
            migrations.CreateModel(
                name="Attempt",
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
                    ("submitted_at", models.DateTimeField(blank=True, null=True)),
                    ("passed", models.PositiveIntegerField(default=0)),
                    ("total", models.PositiveIntegerField(default=0)),
                    ("max_score", models.PositiveSmallIntegerField(default=10)),
                    ("auto_score", models.PositiveSmallIntegerField(blank=True, null=True)),
                    (
                        "teacher_score",
                        models.PositiveSmallIntegerField(
                            blank=True, null=True, verbose_name="Балл"
                        ),
                    ),
                    ("comment", models.TextField(blank=True, verbose_name="Комментарий")),
                    ("checked_at", models.DateTimeField(blank=True, null=True)),
                    ("number", models.PositiveIntegerField()),
                    ("code", models.TextField(blank=True)),
                    (
                        "checked_by",
                        models.ForeignKey(
                            blank=True,
                            null=True,
                            on_delete=django.db.models.deletion.SET_NULL,
                            to="people.teacher",
                        ),
                    ),
                    (
                        "work",
                        models.ForeignKey(
                            on_delete=django.db.models.deletion.CASCADE,
                            related_name="history",
                            to="works.work",
                        ),
                    ),
                ],
                options={
                    "db_table": "school_attempt",
                    "ordering": ["-number"],
                },
            ),
            migrations.AddConstraint(
                model_name="work",
                constraint=models.UniqueConstraint(
                    fields=("student", "task"), name="one_work_per_task"
                ),
            ),
            migrations.AddConstraint(
                model_name="attempt",
                constraint=models.UniqueConstraint(
                    fields=("work", "number"), name="one_attempt_per_number"
                ),
            ),
        ]),
    ]
