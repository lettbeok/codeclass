from django.utils import timezone

from core.tests.base import SchoolTestCase
from works.models import Work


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
