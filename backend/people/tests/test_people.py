"""Учителя, классы и ученики."""
from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import CommandError, call_command
from django.utils import timezone

from core.tests.base import SchoolTestCase
from courses.models import Task, Topic
from people.models import SchoolClass, Student, Teacher

ACCOUNT = {"last_name": "А", "first_name": "Б", "username": "boss",
           "password1": "long-test-pass-1", "password2": "long-test-pass-1"}


class SetupTests(SchoolTestCase):
    def test_first_teacher(self):
        User.objects.all().delete()
        Topic.objects.all().delete()
        self.assertFalse(self.get_json("/api/session/")["configured"])
        remote = self.client.post("/api/teacher/setup/", ACCOUNT, "application/json", REMOTE_ADDR="192.168.1.5")
        self.assertEqual(remote.status_code, 403)
        bad = self.post_json("/api/teacher/setup/", {**ACCOUNT, "password2": "other"})
        self.assertIn("password2", bad.json()["errors"])
        self.assertEqual(self.post_json("/api/teacher/setup/", ACCOUNT).status_code, 200)
        self.assertTrue(Teacher.objects.get().is_superuser)
        self.assertEqual((Topic.objects.count(), Task.objects.count()), (1, 3))
        self.assertEqual(self.get_json("/api/session/")["teacher"]["username"], "boss")
        self.assertEqual(self.post_json("/api/teacher/setup/", {**ACCOUNT, "username": "x"}).status_code, 409)


class AccessTests(SchoolTestCase):
    good = {"username": "teacher", "password": "long-test-pass-1"}

    def test_api_needs_teacher(self):
        self.login_student()
        for url in ("classes/", "works/", "activity/", "topics/", "topic/new/",
                    f"class/{self.cls_a.pk}/", f"topic/{self.topic.pk}/",
                    f"topic/{self.topic.pk}/task/new/", f"task/{self.practice.pk}/"):
            self.assertEqual(self.client.get("/api/teacher/" + url).status_code, 401, url)
        for url in (f"class/{self.cls_a.pk}/", f"student/{self.student.pk}/", f"topic/{self.topic.pk}/",
                    f"task/{self.practice.pk}/"):
            self.assertEqual(self.client.delete("/api/teacher/" + url).status_code, 401, url)

    def test_login(self):
        self.assertEqual(self.post_json("/api/teacher/login/", {**self.good, "password": "no"}).status_code, 400)
        self.assertEqual(self.post_json("/api/teacher/login/", self.good).status_code, 200)
        self.assertEqual(self.client.get("/api/teacher/classes/").status_code, 200)
        self.client.post("/api/teacher/logout/")
        self.assertEqual(self.client.get("/api/teacher/classes/").status_code, 401)

    def test_login_is_throttled(self):
        for _ in range(10):
            self.post_json("/api/teacher/login/", {**self.good, "password": "no"})
        self.assertEqual(self.post_json("/api/teacher/login/", self.good).status_code, 429)

    def test_teachers_cannot_be_added_from_site(self):
        self.login_teacher()
        self.assertEqual(self.post_json("/api/teacher/teachers/", {**ACCOUNT, "username": "third"}).status_code, 404)
        self.assertEqual(self.post_json("/api/teacher/setup/", {**ACCOUNT, "username": "third"}).status_code, 409)
        self.assertEqual(Teacher.objects.count(), 1)

    def test_user_without_teacher_has_no_access(self):
        user = User.objects.create_superuser("admin", password="long-test-pass-1")
        login = self.post_json("/api/teacher/login/", {**self.good, "username": "admin"})
        self.assertEqual(login.status_code, 400)
        self.client.force_login(user)
        self.assertIsNone(self.get_json("/api/session/")["teacher"])
        self.assertEqual(self.client.get("/api/teacher/classes/").status_code, 401)
        self.assertEqual(self.client.get(f"/api/task/{self.graded.pk}/").status_code, 401)


class CreateTeacherTests(SchoolTestCase):
    def run_command(self, username, password="long-test-pass-1"):
        path = "people.management.commands.createteacher."
        with patch("builtins.input", side_effect=["Ли", "Анна", username]), \
                patch(path + "getpass", return_value=password):
            call_command("createteacher", stdout=StringIO())

    def test_new_teacher_can_login(self):
        self.run_command("anna")
        self.assertEqual(str(Teacher.objects.get(username="anna")), "Анна Ли")
        data = {"username": "anna", "password": "long-test-pass-1"}
        self.assertEqual(self.post_json("/api/teacher/login/", data).status_code, 200)

    def test_bad_data(self):
        User.objects.create_user("busy")
        for username, password in (("teacher", "long-test-pass-1"), ("busy", "long-test-pass-1"), ("new", "123")):
            with self.assertRaises(CommandError):
                self.run_command(username, password)
        self.assertEqual(Teacher.objects.count(), 1)


class ClassTests(SchoolTestCase):
    def setUp(self):
        super().setUp()
        self.login_teacher()

    def test_create_and_delete(self):
        pk = self.post_json("/api/teacher/classes/", {"grade": 8, "letter": "A"}).json()["id"]
        again = self.post_json("/api/teacher/classes/", {"grade": 8, "letter": "A"}).json()
        self.assertEqual(again["errors"]["__all__"], ["Класс с таким названием уже есть. Его ведёт: teacher."])
        self.client.delete(f"/api/teacher/class/{pk}/")
        self.assertIsNotNone(SchoolClass.objects.get(name="8A").archived_at)

    def test_class_name_is_chosen(self):
        for data in ({}, {"grade": 12, "letter": "A"}, {"grade": 7, "letter": "А"}, {"grade": 7, "letter": "Б"}, {"grade": "x", "letter": "АБ"}, {"name": "Кружок"}):
            self.assertEqual(self.post_json("/api/teacher/classes/", data).status_code, 400, data)
        for grade in (10, 5):
            self.assertEqual(self.post_json("/api/teacher/classes/", {"grade": grade, "letter": "A"}).status_code, 200)
        self.assertEqual([c["name"] for c in self.get_json("/api/teacher/classes/")["classes"]], ["5A", "7А", "7Б", "10A"])

    def test_same_looking_letters(self):
        """В базе 7А с русской буквой, новый класс с английской."""
        self.assertIn("__all__", self.post_json("/api/teacher/classes/", {"grade": 7, "letter": "A"}).json()["errors"])
        self.assertEqual(self.post_json("/api/teacher/classes/", {"grade": 7, "letter": "B"}).status_code, 200)

    def test_add_student(self):
        url = f"/api/teacher/class/{self.cls_a.pk}/students/"
        pk = self.post_json(url, {"last_name": " Ли ", "first_name": "Анна Мария"}).json()["id"]
        student = Student.objects.get(pk=pk)
        self.assertEqual((str(student), student.school_class), ("Ли Анна Мария", self.cls_a))
        self.assertRegex(student.pin, r"^[0-9]{4}$")
        self.assertIn("__all__", self.post_json(url, {"last_name": "ИВАНОВ", "first_name": "пётр"}).json()["errors"])
        self.assertIn("first_name", self.post_json(url, {"last_name": "Сидоров"}).json()["errors"])
        self.assertEqual(self.cls_a.students.count(), 2)

    def test_edit_student_unlocks(self):
        Student.objects.update(locked_until=timezone.now() + timedelta(minutes=5))
        url = f"/api/teacher/student/{self.student.pk}/"
        row = self.get_json(f"/api/teacher/class/{self.cls_a.pk}/")["students"][0]
        data = {"last_name": row["last_name"], "first_name": row["first_name"], "school_class": self.cls_b.pk, "pin": "5555"}
        self.assertIn("pin", self.put_json(url, {**data, "pin": "55"}).json()["errors"])
        self.assertEqual(self.put_json(url, data).json()["school_class"], self.cls_b.pk)
        self.student.refresh_from_db()
        self.assertEqual((self.student.pin, self.student.is_locked, self.student.school_class), ("5555", False, self.cls_b))

    def test_same_name_in_class(self):
        data = {"last_name": "Ким", "first_name": "Анна", "school_class": self.cls_b.pk, "pin": "1111"}
        self.assertIn("__all__", self.put_json(f"/api/teacher/student/{self.student.pk}/", data).json()["errors"])

    def test_delete_student(self):
        self.client.delete(f"/api/teacher/student/{self.student.pk}/")
        self.assertIsNotNone(Student.objects.get(pk=self.student.pk).archived_at)
