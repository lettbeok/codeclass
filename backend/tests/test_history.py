from courses.models import Task, Topic
from people.models import SchoolClass, Student
from works.models import Attempt, Work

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


class PeopleArchiveTests(SchoolTestCase):
    def setUp(self):
        super().setUp()
        self.login_student()
        self.post_json(f"/api/task/{self.graded.pk}/submit/", {"code": "a"})
        self.student_client, self.client = self.client, self.client_class()
        self.login_teacher()
        self.student_url = f"/api/teacher/student/{self.student.pk}/"
        self.class_url = f"/api/teacher/class/{self.cls_a.pk}/"

    def works(self, query=""):
        return [w["student_archived"] for w in self.get_json("/api/teacher/works/" + query)["page"]["items"]]

    def assert_locked_out(self):
        """Уже вошедший ученик теряет доступ, заново войти нельзя, работы на месте."""
        self.assertEqual(self.student_client.get("/api/topics/").status_code, 401)
        self.assertEqual(self.client_class().post(
            "/api/login/", {"student": self.student.pk, "pin": "1234"}, "application/json").status_code, 400)
        self.assertEqual(self.get_json(f"/api/students/{self.cls_a.pk}/")["students"], [])
        self.assertEqual((self.works(), self.works("?show=all")), ([], [True]))
        self.assertEqual(self.client.get(f"/api/teacher/work/{Work.objects.get().pk}/").status_code, 200)
        self.assertEqual(self.put_json(self.student_url, {}).status_code, 404)

    def test_student(self):
        self.client.delete(self.student_url)
        self.assert_locked_out()
        self.assertEqual(self.get_json(self.class_url)["students"], [])
        self.assertEqual(self.get_json("/api/teacher/classes/")["classes"][0]["students"], 0)
        self.assertEqual([s["name"] for s in self.get_json("/api/teacher/archive/")["students"]], ["Иванов Пётр"])

        self.assertEqual(self.post_json(self.student_url + "restore/").status_code, 200)
        self.assertEqual(self.student_client.get("/api/topics/").status_code, 200)
        self.assertEqual(self.works(), [False])

    def test_class(self):
        self.client.delete(self.class_url)
        self.assert_locked_out()
        self.assertEqual(self.client.get(self.class_url).status_code, 404)
        self.assertEqual([c["name"] for c in self.get_json("/api/classes/")["classes"]], ["7Б"])
        archive = self.get_json("/api/teacher/archive/")
        self.assertEqual(([(c["name"], c["students"]) for c in archive["classes"]], archive["students"]), ([("7А", 1)], []))
        self.assertEqual(self.post_json(self.student_url + "restore/").status_code, 404)

        self.assertEqual(self.post_json(self.class_url + "restore/").status_code, 200)
        self.assertEqual(self.student_client.get("/api/topics/").status_code, 200)
        self.assertEqual(len(self.get_json(self.class_url)["students"]), 1)

    def test_class_name_can_be_used_again(self):
        self.client.delete(self.class_url)
        self.assertEqual(self.post_json("/api/teacher/classes/", {"grade": 7, "letter": "A"}).status_code, 200)
        self.assertIn("__all__", self.post_json("/api/teacher/classes/", {"grade": 7, "letter": "A"}).json()["errors"])
        response = self.post_json(self.class_url + "restore/")
        self.assertEqual((response.status_code, response.json()["error"]), (409, "Класс с таким названием уже есть. Его ведёт: teacher."))
        self.assertIsNotNone(SchoolClass.objects.get(pk=self.cls_a.pk).archived_at)

    def test_student_name_can_be_used_again(self):
        self.client.delete(self.student_url)
        add = self.post_json(self.class_url + "students/", {"last_name": "Иванов", "first_name": "Пётр"})
        self.assertEqual(add.status_code, 200)
        self.assertEqual(self.post_json(self.student_url + "restore/").status_code, 409)
        new = Student.active().get(school_class=self.cls_a)
        form = {"last_name": "Иванов", "first_name": "Пётр", "school_class": self.cls_a.pk, "pin": "1111"}
        self.assertEqual(self.put_json(f"/api/teacher/student/{new.pk}/", form).status_code, 200)

    def test_student_cannot_be_moved_to_archived_class(self):
        self.client.delete(f"/api/teacher/class/{self.cls_b.pk}/")
        form = {"last_name": "Иванов", "first_name": "Пётр", "school_class": self.cls_b.pk, "pin": "1234"}
        self.assertIn("school_class", self.put_json(self.student_url, form).json()["errors"])

    def test_topic_keeps_archived_class(self):
        """Иначе после сохранения тема без отметок открылась бы всем классам."""
        self.topic.classes.set([self.cls_a])
        self.client.delete(self.class_url)
        url = f"/api/teacher/topic/{self.topic.pk}/"
        data = self.get_json(url)
        self.assertEqual([c["name"] for c in data["classes"]], ["7А (в архиве)", "7Б"])
        self.assertEqual(self.put_json(url, data["topic"]).status_code, 200)
        self.assertEqual(list(self.topic.classes.all()), [self.cls_a])
        self.assertEqual([c["name"] for c in self.get_json("/api/teacher/topic/new/")["classes"]], ["7Б"])
