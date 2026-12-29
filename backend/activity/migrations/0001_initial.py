"""Таблицы уже созданы миграциями school. Здесь приложение только становится их владельцем: SQL не выполняется."""
import django.db.models.deletion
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
                name="Event",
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
                    ("uuid", models.UUIDField(unique=True)),
                    (
                        "kind",
                        models.CharField(
                            choices=[
                                ("copy", "Копирование"),
                                ("cut", "Вырезание"),
                                ("paste", "Вставка"),
                                ("tab", "Другая вкладка"),
                                ("window", "Другое окно"),
                                ("close", "Покинул страницу"),
                            ],
                            max_length=10,
                        ),
                    ),
                    ("started_at", models.DateTimeField(db_index=True)),
                    (
                        "duration",
                        models.FloatField(
                            blank=True, null=True, verbose_name="Длительность, секунд"
                        ),
                    ),
                    ("text", models.TextField(blank=True, verbose_name="Текст")),
                    (
                        "length",
                        models.PositiveIntegerField(default=0, verbose_name="Символов"),
                    ),
                    (
                        "from_site",
                        models.BooleanField(
                            default=False, verbose_name="Скопировано на этом же сайте"
                        ),
                    ),
                    (
                        "student",
                        models.ForeignKey(
                            on_delete=django.db.models.deletion.CASCADE,
                            related_name="events",
                            to="people.student",
                        ),
                    ),
                    (
                        "task",
                        models.ForeignKey(
                            blank=True,
                            null=True,
                            on_delete=django.db.models.deletion.CASCADE,
                            to="courses.task",
                        ),
                    ),
                    (
                        "topic",
                        models.ForeignKey(
                            blank=True,
                            null=True,
                            on_delete=django.db.models.deletion.CASCADE,
                            to="courses.topic",
                        ),
                    ),
                ],
                options={
                    "db_table": "school_event",
                    "ordering": ["-started_at"],
                },
            ),
        ]),
    ]
