import django.contrib.auth.models
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def users_to_teachers(apps, schema_editor):
    """До этой миграции каждый пользователь был учителем: добавляем к нему запись Teacher."""
    User, Teacher = apps.get_model("auth", "User"), apps.get_model("school", "Teacher")
    for pk in User.objects.values_list("pk", flat=True):
        Teacher(user_ptr_id=pk).save_base(raw=True)     # raw: саму запись User не трогаем


class Migration(migrations.Migration):

    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
        ("school", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Teacher",
            fields=[
                ("user_ptr", models.OneToOneField(
                    auto_created=True, on_delete=django.db.models.deletion.CASCADE, parent_link=True,
                    primary_key=True, serialize=False, to=settings.AUTH_USER_MODEL)),
            ],
            options={"verbose_name": "Учитель", "verbose_name_plural": "Учителя"},
            bases=("auth.user",),
            managers=[("objects", django.contrib.auth.models.UserManager())],
        ),
        migrations.RunPython(users_to_teachers, migrations.RunPython.noop),
    ]
