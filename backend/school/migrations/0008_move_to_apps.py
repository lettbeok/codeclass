"""Таблицы перешли к приложениям people, courses, activity и works.
Из учёта school модели убираются, сами таблицы и данные не меняются: SQL не выполняется."""
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("school", "0007_class_order"),
        ("people", "0001_initial"),
        ("courses", "0001_initial"),
        ("activity", "0001_initial"),
        ("works", "0001_initial"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(state_operations=[
            migrations.DeleteModel(name)
            for name in ("Attempt", "Work", "Event", "TestCase", "Task", "Topic", "Student", "SchoolClass", "Teacher")
        ]),
    ]
