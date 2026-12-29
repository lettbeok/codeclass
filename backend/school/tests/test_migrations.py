from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase
from django.utils import timezone


class MigrationTests(TransactionTestCase):
    """Обновление базы, созданной прежними версиями сайта: данные должны сохраниться."""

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

    def test_submitted_works_get_history(self):
        old = self.migrate("0003_work_checked_by_teacher")

        def create(model, /, **fields):
            return old.get_model("school", model).objects.create(**fields)

        student = create("Student", school_class=create("SchoolClass", name="7А"), last_name="А", first_name="Б")
        topic = create("Topic", title="Тема")
        done, draft = (create("Task", topic=topic, title=t, statement="Условие") for t in "ab")
        now = timezone.now()
        create("Work", student=student, task=done, code="x", submitted_at=now, attempts=3, passed=1, total=2,
               auto_score=6, teacher_score=8, comment="Хорошо", checked_at=now)
        create("Work", student=student, task=draft, code="y", attempts=1)

        new = self.migrate("0004_attempts_archive_max_score")
        a = new.get_model("school", "Attempt").objects.get()
        self.assertEqual((a.work.task_id, a.number, a.code, a.submitted_at), (done.pk, 3, "x", now))
        self.assertEqual((a.passed, a.total, a.auto_score, a.teacher_score, a.comment, a.max_score), (1, 2, 6, 8, "Хорошо", 10))

    def test_teachers_keep_all_classes(self):
        old = self.migrate("0005_archive_classes_students")
        for name in "ab":
            old.get_model("school", "Teacher").objects.create(username=name)
        for name, archived_at in (("7А", None), ("6А", timezone.now())):
            old.get_model("school", "SchoolClass").objects.create(name=name, archived_at=archived_at)

        new = self.migrate("0006_class_teachers")
        self.assertEqual([c.teachers.count() for c in new.get_model("school", "SchoolClass").objects.all()], [2, 2])
