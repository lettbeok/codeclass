"""Темы и задачи."""

from core.tests.base import SchoolTestCase
from courses.models import Task, Topic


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
