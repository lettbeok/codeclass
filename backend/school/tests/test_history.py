from school.models import Attempt, Task, Topic, Work

from .base import SchoolTestCase


class HistoryTests(SchoolTestCase):
    """Каждая сдача хранится отдельно, оценка не пропадает после возврата работы."""

    def submit(self, task, code, *outputs):
        self.login_student()
        return self.post_json(f"/api/task/{task.pk}/submit/", {"code": code, "outputs": self.outputs(task, *outputs)})

    def work_url(self):
        return f"/api/teacher/work/{Work.objects.get().pk}/"

    def test_grade_survives_return(self):
        self.submit(self.graded, "a", "1", "x")
        self.login_teacher()
        self.put_json(self.work_url(), {"teacher_score": 4, "comment": "Исправьте"})
        self.post_json(self.work_url() + "return/")
        self.submit(self.graded, "b", "1", "secret-out")
        self.login_teacher()
        data = self.get_json(self.work_url())
        self.assertEqual((data["score"], data["checked"]), (10, False))
        self.assertEqual([(a["number"], a["code"], a["score"], a["checked"], a["comment"]) for a in data["history"]],
                         [(2, "b", 10, False, ""), (1, "a", 4, True, "Исправьте")])

    def test_recheck_updates_only_last_attempt(self):
        self.submit(self.practice, "a", "1", "secret-out")
        self.submit(self.practice, "b", "1", "secret-out")
        self.login_teacher()
        self.post_json(self.work_url() + "recheck/", {"outputs": self.outputs(self.practice, "1", "x")})
        self.assertEqual(list(Attempt.objects.values_list("number", "passed")), [(2, 1), (1, 2)])

    def test_recheck_of_changed_draft_keeps_history(self):
        self.submit(self.practice, "a", "1", "secret-out")
        self.post_json(f"/api/task/{self.practice.pk}/draft/", {"code": "changed"})
        self.login_teacher()
        self.post_json(self.work_url() + "recheck/", {"outputs": self.outputs(self.practice, "x", "x")})
        self.assertEqual((Attempt.objects.get().code, Attempt.objects.get().passed), ("a", 2))

    def test_second_submit_is_not_recorded(self):
        self.submit(self.graded, "a")
        self.assertEqual(self.submit(self.graded, "b").status_code, 409)
        self.assertEqual(Attempt.objects.count(), 1)


class MaxScoreTests(SchoolTestCase):
    def set_max(self, value):
        self.login_teacher()
        url = f"/api/teacher/task/{self.graded.pk}/"
        return self.put_json(url, {**self.get_json(url)["task"], "max_score": value})

    def test_auto_score(self):
        for total, scores in ((2, [1, 2]), (5, [1, 5]), (20, [1, 20]), (100, [1, 100])):
            work = Work(max_score=total)
            for passed, score in zip((0, 3), scores):
                work.set_results(passed, 3)
                self.assertEqual(work.auto_score, score)

    def test_submitted_work_keeps_its_scale(self):
        self.assertEqual(self.set_max(5).status_code, 200)
        self.login_student()
        answer = {"code": "a", "outputs": self.outputs(self.graded, "1", "secret-out")}
        self.assertEqual(self.post_json(f"/api/task/{self.graded.pk}/submit/", answer).json()["score"], 5)
        self.set_max(20)
        url = f"/api/teacher/work/{Work.objects.get().pk}/"
        self.assertEqual(self.get_json(url)["max_score"], 5)
        self.assertIn("teacher_score", self.put_json(url, {"teacher_score": 6}).json()["errors"])
        self.assertEqual(self.put_json(url, {"teacher_score": 5}).status_code, 200)

    def test_limits(self):
        for value in (1, 101, "", None):
            self.assertIn("max_score", self.set_max(value).json()["errors"])


class ArchiveTests(SchoolTestCase):
    def setUp(self):
        super().setUp()
        self.login_student()
        self.post_json(f"/api/task/{self.graded.pk}/submit/", {"code": "a"})

    def student_sees(self):
        self.login_student()
        return [t["title"] for topic in self.get_json("/api/topics/")["topics"] for t in topic["tasks"]]

    def gradebook(self):
        return [(t["name"], t["is_archived"]) for t in self.get_json(f"/api/teacher/class/{self.cls_a.pk}/")["tasks"]]

    def test_task(self):
        url = f"/api/teacher/task/{self.graded.pk}/"
        self.login_teacher()
        self.client.delete(url)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual([t["title"] for t in self.get_json("/api/teacher/topics/")["topics"][0]["tasks"]], ["Сумма"])
        self.assertEqual(self.gradebook(), [("Контрольная", True)])
        self.assertEqual(self.get_json(f"/api/teacher/class/{self.cls_b.pk}/")["tasks"], [])
        self.assertEqual(len(self.get_json("/api/teacher/works/")["page"]["items"]), 1)
        self.assertEqual(self.student_sees(), ["Сумма"])
        self.assertEqual(self.client.get(f"/api/task/{self.graded.pk}/").status_code, 404)
        self.assertEqual([w["can_open"] for w in self.get_json("/api/scores/")["works"]], [False])

        self.login_teacher()
        self.assertEqual(self.post_json(url + "restore/").status_code, 200)
        self.assertEqual(self.post_json(url + "restore/").status_code, 404)
        self.assertEqual(self.gradebook(), [("Контрольная", False)])
        self.assertEqual(self.student_sees(), ["Сумма", "Контрольная"])
        self.assertEqual([w["can_open"] for w in self.get_json("/api/scores/")["works"]], [True])

    def test_topic(self):
        self.login_teacher()
        self.client.delete(f"/api/teacher/task/{self.practice.pk}/")
        self.client.delete(f"/api/teacher/topic/{self.topic.pk}/")
        for url in (f"topic/{self.topic.pk}/", f"task/{self.graded.pk}/", f"topic/{self.topic.pk}/task/new/"):
            self.assertEqual(self.client.get("/api/teacher/" + url).status_code, 404)
        self.assertEqual(self.gradebook(), [("Контрольная", True)])
        archive = self.get_json("/api/teacher/archive/")
        self.assertEqual(([t["tasks"] for t in archive["topics"]], archive["tasks"]), ([1], []))
        self.assertEqual(self.post_json(f"/api/teacher/task/{self.practice.pk}/restore/").status_code, 404)
        self.assertEqual(self.student_sees(), [])

        self.login_teacher()
        self.post_json(f"/api/teacher/topic/{self.topic.pk}/restore/")
        self.assertEqual([t["name"] for t in self.get_json("/api/teacher/archive/")["tasks"]], ["Сумма"])
        self.assertEqual(self.student_sees(), ["Контрольная"])

    def test_nothing_is_deleted(self):
        self.login_teacher()
        self.client.delete(f"/api/teacher/topic/{self.topic.pk}/")
        self.assertEqual((Topic.objects.count(), Task.objects.count(), Work.objects.count()), (1, 2, 1))
