from django.db import migrations, models


def give_all_classes(apps, schema_editor):
    """До этой версии все учителя видели все классы. Доступ сохраняем, лишнее учителя уберут сами."""
    teachers = list(apps.get_model("school", "Teacher").objects.all())
    for school_class in apps.get_model("school", "SchoolClass").objects.all():
        school_class.teachers.add(*teachers)


class Migration(migrations.Migration):

    dependencies = [
        ("school", "0005_archive_classes_students"),
    ]

    operations = [
        migrations.AddField(
            model_name="schoolclass",
            name="teachers",
            field=models.ManyToManyField(
                related_name="classes", to="school.teacher", verbose_name="Учителя"
            ),
        ),
        migrations.AlterConstraint(
            model_name="schoolclass",
            name="unique_active_class",
            constraint=models.UniqueConstraint(
                condition=models.Q(("archived_at", None)),
                fields=("name",),
                name="unique_active_class",
            ),
        ),
        migrations.RunPython(give_all_classes, migrations.RunPython.noop),
    ]
