import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    """Номера учителей совпадают с номерами пользователей, поэтому прежние отметки сохраняются."""

    dependencies = [("school", "0002_teacher")]

    operations = [
        migrations.AlterField(
            model_name="work",
            name="checked_by",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    to="school.teacher"),
        ),
    ]
