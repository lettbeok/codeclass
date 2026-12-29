import django.db.models.functions.text
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("school", "0006_class_teachers"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="schoolclass",
            options={
                "ordering": [django.db.models.functions.text.Length("name"), "name"]
            },
        ),
    ]
