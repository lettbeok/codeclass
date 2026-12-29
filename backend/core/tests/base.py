import json

from django.core.cache import cache
from django.test import TestCase

from courses.models import Task, Topic
from courses.models import TestCase as TaskTest
from people.models import SchoolClass, Student, Teacher


class SchoolTestCase(TestCase):
    """Общие данные: класс, ученик, учитель, тема с упражнением и работой на оценивание."""

    @classmethod
    def setUpTestData(cls):
        cls.cls_a = SchoolClass.objects.create(name="7А")
        cls.cls_b = SchoolClass.objects.create(name="7Б")
        cls.student = Student.objects.create(
            school_class=cls.cls_a, last_name="Иванов", first_name="Пётр", pin="1234")
        cls.other = Student.objects.create(
            school_class=cls.cls_b, last_name="Ким", first_name="Анна", pin="4321")
        cls.teacher = Teacher.objects.create_superuser("teacher", password="long-test-pass-1")
        for school_class in (cls.cls_a, cls.cls_b):
            school_class.teachers.add(cls.teacher)
        cls.topic = Topic.objects.create(title="Вывод", content="## Заголовок")
        cls.practice = cls.make_task("Сумма", Task.PRACTICE)
        cls.graded = cls.make_task("Контрольная", Task.GRADED)

    @classmethod
    def make_task(cls, title, kind):
        task = Task.objects.create(topic=cls.topic, title=title, kind=kind, statement="Условие", starter_code="# код")
        TaskTest.objects.create(task=task, stdin="1", expected="1")
        TaskTest.objects.create(task=task, stdin="secret-in", expected="secret-out", is_hidden=True)
        return task

    def setUp(self):
        cache.clear()

    def login_student(self, student=None):
        student = student or self.student
        return self.post_json("/api/login/", {"student": student.pk, "pin": student.pin})

    def login_teacher(self):
        self.client.force_login(self.teacher)

    def post_json(self, url, data=None, method="post"):
        body = data if isinstance(data, str) else json.dumps(data or {})
        return getattr(self.client, method)(url, body, content_type="application/json")

    def put_json(self, url, data):
        return self.post_json(url, data, "put")

    def get_json(self, url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, url)
        return response.json()

    def outputs(self, task, *values):
        return {str(t.pk): {"out": v, "error": ""} for t, v in zip(task.tests.all(), values)}
