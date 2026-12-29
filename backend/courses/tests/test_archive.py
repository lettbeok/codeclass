"""Архив тем и задач."""
from core.tests.base import SchoolTestCase
from courses.models import Task, Topic
from works.models import Work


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
