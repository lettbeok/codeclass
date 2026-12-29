from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class TeacherMigrationTests(TransactionTestCase):
    """База, созданная до появления Teacher: учителя и отметки о проверке должны сохраниться."""

    def migrate(self, name):
        executor = MigrationExecutor(connection)
        executor.migrate([("school", name)])
        return MigrationExecutor(connection).loader.project_state([("school", name)]).apps

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())

    def test_users_become_teachers(self):
        old = self.migrate("0001_initial")
        user = old.get_model("auth", "User").objects.create(username="old", last_name="Ли", password="hash")
        school_class = old.get_model("school", "SchoolClass").objects.create(name="7А")
        student = old.get_model("school", "Student").objects.create(school_class=school_class, last_name="А", first_name="Б")
        topic = old.get_model("school", "Topic").objects.create(title="Тема")
        task = old.get_model("school", "Task").objects.create(topic=topic, title="Задача", statement="Условие")
        old.get_model("school", "Work").objects.create(student=student, task=task, checked_by=user)

        new = self.migrate("0003_work_checked_by_teacher")
        teacher = new.get_model("school", "Teacher").objects.get()
        self.assertEqual((teacher.pk, teacher.username, teacher.last_name, teacher.password), (user.pk, "old", "Ли", "hash"))
        self.assertEqual(new.get_model("school", "Work").objects.get().checked_by_id, teacher.pk)
