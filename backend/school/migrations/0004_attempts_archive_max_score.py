import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


COPIED = ("submitted_at", "passed", "total", "auto_score", "teacher_score", "checked_at", "checked_by_id", "code")


def works_to_attempts(apps, schema_editor):
    """У сданных работ сохранилась только последняя сдача: переносим её в историю."""
    Work, Attempt = apps.get_model("school", "Work"), apps.get_model("school", "Attempt")
    Attempt.objects.bulk_create((
        Attempt(work_id=work.pk, number=work.attempts, comment=work.comment if work.checked_at else "",
                **{name: getattr(work, name) for name in COPIED})
        for work in Work.objects.filter(submitted_at__isnull=False).iterator()), batch_size=200)


class Migration(migrations.Migration):

    dependencies = [
        ("school", "0003_work_checked_by_teacher"),
    ]

    operations = [
        migrations.AddField(
            model_name="task",
            name="archived_at",
            field=models.DateTimeField(
                blank=True, null=True, verbose_name="В архиве с"
            ),
        ),
        migrations.AddField(
            model_name="task",
            name="max_score",
            field=models.PositiveSmallIntegerField(
                default=10,
                validators=[
                    django.core.validators.MinValueValidator(2),
                    django.core.validators.MaxValueValidator(100),
                ],
                verbose_name="Максимальный балл",
            ),
        ),
        migrations.AddField(
            model_name="topic",
            name="archived_at",
            field=models.DateTimeField(
                blank=True, null=True, verbose_name="В архиве с"
            ),
        ),
        migrations.AddField(
            model_name="work",
            name="max_score",
            field=models.PositiveSmallIntegerField(default=10),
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
                        to="school.teacher",
                    ),
                ),
                (
                    "work",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="history",
                        to="school.work",
                    ),
                ),
            ],
            options={
                "ordering": ["-number"],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("work", "number"), name="one_attempt_per_number"
                    )
                ],
            },
        ),
        migrations.RunPython(works_to_attempts, migrations.RunPython.noop),
    ]
