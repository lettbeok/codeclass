from django.utils import timezone

from courses.models import Topic
from works.models import Work

from .base import SchoolTestCase


class LoginTests(SchoolTestCase):
    def try_pin(self, student, pin):
        return self.post_json("/api/login/", {"student": student, "pin": pin})

    def test_login_and_logout(self):
        self.assertEqual(self.login_student().status_code, 200)
        self.assertEqual(self.get_json("/api/session/")["student"],
                         {"id": self.student.pk, "name": "Иванов Пётр", "school_class": "7А"})
        self.client.post("/api/logout/")
        self.assertIsNone(self.get_json("/api/session/")["student"])
        self.assertEqual(self.client.get("/api/topics/").status_code, 401)

    def test_locked_after_five_errors(self):
        for _ in range(5):
            response = self.try_pin(self.student.pk, "0000")
        self.assertIn("Слишком много ошибок", response.json()["error"])
        self.assertIn("Слишком много ошибок", self.login_student().json()["error"])
        self.student.refresh_from_db()
        self.assertTrue(self.student.is_locked)

    def test_success_resets_error_counter(self):
        self.try_pin(self.student.pk, "0000")
        self.login_student()
        self.student.refresh_from_db()
        self.assertEqual(self.student.failed_logins, 0)

    def test_bad_student_id(self):
        for value in ("", "abc", "999999", "²", None, [1], 10**30):
            with self.subTest(value=value):
                response = self.try_pin(value, "1")
                self.assertEqual((response.status_code, response.json()["error"]), (400, "Выберите класс и свою фамилию."))

    def test_lists_for_login(self):
        self.assertEqual(self.get_json("/api/classes/")["classes"][0], {"id": self.cls_a.pk, "name": "7А"})
        self.assertEqual(self.get_json(f"/api/students/{self.cls_a.pk}/"),
                         {"students": [{"id": self.student.pk, "name": "Иванов Пётр"}]})


class VisibilityTests(SchoolTestCase):
    def test_topic_for_other_class_is_hidden(self):
        self.topic.classes.set([self.cls_b])
        self.login_student()
        self.assertEqual(self.get_json("/api/topics/"), {"topics": []})
        self.assertEqual(self.client.get(f"/api/topic/{self.topic.pk}/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/task/{self.practice.pk}/").status_code, 404)
        self.assertEqual(self.post_json(f"/api/task/{self.practice.pk}/submit/").status_code, 404)

    def test_unpublished_is_hidden(self):
        self.practice.is_published = False
        self.practice.save()
        self.login_student()
        self.assertEqual(self.client.get(f"/api/task/{self.practice.pk}/").status_code, 404)
        for tasks in (self.get_json(f"/api/topic/{self.topic.pk}/")["tasks"],
                      self.get_json("/api/topics/")["topics"][0]["tasks"]):
            self.assertEqual([t["title"] for t in tasks], ["Контрольная"])
        Topic.objects.update(is_published=False)
        self.assertEqual(self.client.get(f"/api/topic/{self.topic.pk}/").status_code, 404)

    def test_anonymous(self):
        for url in ("topics/", f"topic/{self.topic.pk}/", f"task/{self.practice.pk}/", "scores/"):
            self.assertEqual(self.client.get("/api/" + url).status_code, 401)
        for name in ("draft", "check", "submit"):
            self.assertEqual(self.post_json(f"/api/task/{self.practice.pk}/{name}/").status_code, 401)
        self.assertEqual(self.post_json("/api/event/").status_code, 401)

    def test_teacher_preview_creates_no_work(self):
        self.login_teacher()
        self.assertTrue(self.get_json(f"/api/topic/{self.topic.pk}/")["preview"])
        self.assertTrue(self.get_json(f"/api/task/{self.practice.pk}/")["preview"])
        self.assertFalse(Work.objects.exists())


class SolveTests(SchoolTestCase):
    def setUp(self):
        super().setUp()
        self.login_student()

    def test_open_creates_work_with_starter_code(self):
        response = self.client.get(f"/api/task/{self.practice.pk}/")
        self.assertNotContains(response, "secret-out")
        self.assertEqual(response.json()["examples"], [{"stdin": "1", "expected": "1"}])
        self.assertEqual(Work.objects.get().code, "# код")

    def test_comment_is_hidden_until_review(self):
        Work.objects.create(student=self.student, task=self.graded, submitted_at=timezone.now(), comment="черновик")
        self.assertNotContains(self.client.get(f"/api/task/{self.graded.pk}/"), "черновик")
        self.assertNotContains(self.client.get("/api/scores/"), "черновик")

    def test_draft(self):
        url = f"/api/task/{self.graded.pk}/draft/"
        self.assertEqual(self.post_json(url, {"code": "x"}).json(), {"saved": False})
        self.client.get(f"/api/task/{self.graded.pk}/")
        self.assertEqual(self.post_json(url, {"code": "x = 1"}).json(), {"saved": True})
        self.assertEqual(Work.objects.get().code, "x = 1")
        Work.objects.update(submitted_at=timezone.now())
        self.assertEqual(self.post_json(url, {"code": "new"}).json(), {"saved": False})

    def test_check_shows_only_open_tests(self):
        response = self.post_json(f"/api/task/{self.graded.pk}/check/", {"outputs": self.outputs(self.graded, "1")})
        self.assertEqual(len(response.json()["results"]), 1)
        self.assertFalse(Work.objects.exists())

    def test_practice_can_be_resubmitted(self):
        url = f"/api/task/{self.practice.pk}/submit/"
        first = self.post_json(url, {"code": "a", "outputs": self.outputs(self.practice, "1", "wrong")})
        self.assertEqual((first.json()["passed"], first.json()["total"], first.json()["score"]), (1, 2, None))
        self.assertNotIn("expected", first.json()["results"][1])
        self.post_json(url, {"code": "b", "outputs": self.outputs(self.practice, "1\n", "secret-out")})
        work = Work.objects.get()
        self.assertEqual((work.code, work.attempts, work.is_solved), ("b", 2, True))

    def test_graded_is_submitted_once(self):
        url = f"/api/task/{self.graded.pk}/submit/"
        self.assertEqual(self.post_json(url, {"code": "a", "outputs": self.outputs(self.graded, "1", "x")}).json()["score"], 6)
        self.assertEqual(self.post_json(url, {"code": "b"}).status_code, 409)
        self.assertEqual(Work.objects.get().code, "a")
        self.assertTrue(self.get_json(f"/api/task/{self.graded.pk}/")["locked"])
        self.assertEqual(self.get_json("/api/scores/")["works"][0]["score"], 6)

    def test_garbage_body(self):
        for body in ("", "[]", "{", '{"outputs": [1]}', '{"outputs": {"1": 5}}'):
            with self.subTest(body=body):
                self.assertEqual(self.post_json(f"/api/task/{self.practice.pk}/submit/", body).status_code, 200)
