from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("school", "0004_attempts_archive_max_score"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="student",
            name="unique_student",
        ),
        migrations.AddField(
            model_name="schoolclass",
            name="archived_at",
            field=models.DateTimeField(
                blank=True, null=True, verbose_name="В архиве с"
            ),
        ),
        migrations.AddField(
            model_name="student",
            name="archived_at",
            field=models.DateTimeField(
                blank=True, null=True, verbose_name="В архиве с"
            ),
        ),
        migrations.AlterField(
            model_name="schoolclass",
            name="name",
            field=models.CharField(max_length=20, verbose_name="Название класса"),
        ),
        migrations.AddConstraint(
            model_name="schoolclass",
            constraint=models.UniqueConstraint(
                condition=models.Q(("archived_at", None)),
                fields=("name",),
                name="unique_active_class",
                violation_error_message="Класс с таким названием уже есть.",
            ),
        ),
        migrations.AddConstraint(
            model_name="student",
            constraint=models.UniqueConstraint(
                condition=models.Q(("archived_at", None)),
                fields=("school_class", "last_name", "first_name"),
                name="unique_active_student",
                violation_error_message="В этом классе уже есть ученик с такими фамилией и именем.",
            ),
        ),
    ]
