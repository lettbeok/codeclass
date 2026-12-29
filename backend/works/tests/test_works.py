"""Проверка работ."""
from django.utils import timezone

from core.tests.base import SchoolTestCase
from works.models import Work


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
