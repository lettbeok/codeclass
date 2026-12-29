from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import CommandError, call_command
from django.utils import timezone

from school.models import SchoolClass, Student, Task, Teacher, Topic, Work

from .base import SchoolTestCase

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
        path = "school.management.commands.createteacher."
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


class CourseTests(SchoolTestCase):
    def setUp(self):
        super().setUp()
        self.login_teacher()

    def test_topic(self):
        form = self.get_json("/api/teacher/topic/new/")["topic"]
        self.assertEqual(form["order"], 2)
        pk = self.post_json("/api/teacher/topic/new/", {**form, "title": "Циклы", "classes": [self.cls_a.pk]}).json()["id"]
        url = f"/api/teacher/topic/{pk}/"
        form = self.get_json(url)["topic"]
        self.assertEqual((form["classes"], form["is_published"]), ([self.cls_a.pk], True))
        self.put_json(url, {**form, "classes": [], "is_published": False})
        topic = Topic.objects.get(pk=pk)
        self.assertEqual((topic.classes.count(), topic.is_published), (0, False))
        self.assertIn("title", self.put_json(url, {**form, "title": ""}).json()["errors"])
        self.client.delete(url)
        self.assertIsNotNone(Topic.objects.get(pk=pk).archived_at)

    def test_task_with_tests(self):
        new = f"/api/teacher/topic/{self.topic.pk}/task/new/"
        form = {**self.get_json(new)["task"], "title": "Новая", "statement": "Условие"}
        bad = self.post_json(new, {**form, "title": "", "tests": [{"stdin": "1", "expected": ""}]}).json()
        self.assertIn("title", bad["errors"])
        self.assertIn("expected", bad["test_errors"][0])
        pk = self.post_json(new, {**form, "tests": [{"stdin": " 1 ", "expected": "1"}, {"stdin": "2", "expected": "2"}]}).json()["id"]
        url = f"/api/teacher/task/{pk}/"
        form = self.get_json(url)["task"]
        self.assertEqual([t["stdin"] for t in form["tests"]], [" 1 ", "2"])
        form["tests"][0]["delete"] = True
        form["tests"][1]["is_hidden"] = True
        form["tests"].append({"stdin": "3", "expected": "3"})
        self.assertEqual(self.put_json(url, form).status_code, 200)
        self.assertEqual(list(Task.objects.get(pk=pk).tests.values_list("stdin", "is_hidden")), [("2", True), ("3", False)])
        self.client.delete(url)
        self.assertIsNotNone(Task.objects.get(pk=pk).archived_at)

    def test_test_of_other_task_is_not_changed(self):
        url = f"/api/teacher/task/{self.practice.pk}/"
        form = self.get_json(url)["task"]
        foreign = self.graded.tests.first()
        form["tests"][0].update(id=foreign.pk, expected="взлом")
        self.put_json(url, form)
        foreign.refresh_from_db()
        self.assertEqual((foreign.expected, foreign.task_id), ("1", self.graded.pk))


class ReviewTests(SchoolTestCase):
    def setUp(self):
        super().setUp()
        self.login_teacher()
        self.work = Work.objects.create(student=self.student, task=self.graded, code="print(1)",
                                        submitted_at=timezone.now(), passed=2, total=2, auto_score=10)
        self.url = f"/api/teacher/work/{self.work.pk}/"

    def listed(self, query=""):
        return [w["id"] for w in self.get_json("/api/teacher/works/" + query)["page"]["items"]]

    def test_lists(self):
        for query in ("", f"?class={self.cls_a.pk}", "?show=all", "?page=abc"):
            self.assertEqual(self.listed(query), [self.work.pk])
        self.assertEqual(self.listed(f"?class={self.cls_b.pk}"), [])
        self.assertEqual(self.get_json("/api/teacher/classes/")["classes"][0]["students"], 1)
        journal = self.get_json(f"/api/teacher/class/{self.cls_a.pk}/")
        self.assertEqual(journal["students"][0]["works"], [{"id": self.work.pk, "score": 10, "max_score": 10, "checked": False}])

    def test_review(self):
        self.put_json(self.url, {"teacher_score": 7, "comment": "Хорошо"})
        self.work.refresh_from_db()
        self.assertEqual((self.work.score, self.work.auto_score, self.work.checked_by), (7, 10, self.teacher))
        self.assertEqual(self.listed(), [])

    def test_bad_score(self):
        self.assertIn("teacher_score", self.put_json(self.url, {"teacher_score": 11}).json()["errors"])
        self.work.refresh_from_db()
        self.assertIsNone(self.work.checked_at)

    def test_return_to_student(self):
        self.post_json(self.url + "return/")
        self.work.refresh_from_db()
        self.assertIsNone(self.work.submitted_at)
        self.assertEqual((self.work.code, self.work.score), ("print(1)", None))

    def test_unsubmitted_work_cannot_be_graded(self):
        Work.objects.update(submitted_at=None)
        self.assertEqual(self.put_json(self.url, {"teacher_score": 7}).status_code, 409)
        self.assertEqual(self.post_json(self.url + "recheck/").status_code, 404)

    def test_recheck(self):
        data = self.post_json(self.url + "recheck/", {"outputs": self.outputs(self.graded, "1", "wrong")}).json()
        self.assertEqual((data["passed"], data["score"], data["changed"]), (1, 6, True))
        self.assertEqual(data["results"][1]["expected"], "secret-out")

    def test_activity(self):
        for query in ("", "?kind=paste", f"?class={self.cls_a.pk}&student={self.student.pk}&kind=away"):
            self.assertEqual(self.get_json("/api/teacher/activity/" + query)["page"]["items"], [])
