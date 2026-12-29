"""Архив классов и учеников."""
from core.tests.base import SchoolTestCase
from people.models import SchoolClass, Student
from works.models import Work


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
