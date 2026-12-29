"""Учитель видит только свои классы. Темы и задачи общие."""
from io import StringIO

from django.core.management import CommandError, call_command
from django.utils import timezone

from activity.models import Event
from core import openapi
from core.tests.base import SchoolTestCase
from people.models import SchoolClass, Student, Teacher
from works.models import Work


class AccessTests(SchoolTestCase):
    """self.teacher ведёт 7А, коллега только 7Б."""

    def setUp(self):
        super().setUp()
        self.colleague = Teacher.objects.create_user("anna", last_name="Ли", first_name="Анна")
        self.cls_a.teachers.set([self.teacher])
        self.cls_b.teachers.set([self.colleague])
        self.work = self.make_work(self.student)
        self.client.force_login(self.colleague)

    def make_work(self, student):
        now = timezone.now()
        Event.objects.create(uuid=f"00000000-0000-4000-8000-{student.pk:012}", student=student, topic=self.topic,
                             task=self.graded, kind=Event.TAB, started_at=now)
        return Work.objects.create(student=student, task=self.graded, submitted_at=now, passed=1, total=2)

    def class_url(self, school_class, tail=""):
        return f"/api/teacher/class/{school_class.pk}/{tail}"

    def names(self, url, key):
        return [x["name"] for x in self.get_json(url)[key]]

    def test_every_address_of_foreign_class_is_closed(self):
        """Перебирает адреса из описания API, поэтому новый адрес тоже будет проверен."""
        ids = {"class": self.cls_a.pk, "student": self.student.pk, "work": self.work.pk}
        checked = 0
        for archived in (False, True):
            for obj in (self.cls_a, self.student):
                obj.archived_at = timezone.now() if archived else None
                obj.save()
            for url, methods in openapi.collect("PATHS").items():
                kind = url.split("/")[1] if url.startswith("teacher/") else ""
                if kind not in ids or "{pk}" not in url:
                    continue
                address = "/api/" + url.format(pk=ids[kind], teacher_id=self.teacher.pk)
                for method in methods:
                    data = {"teacher": self.colleague.pk, "last_name": "Ли", "first_name": "Анна", "teacher_score": 5}
                    response = self.client.get(address) if method == "get" else self.post_json(address, data, method)
                    self.assertEqual(response.status_code, 404, f"{method} {url}")
                    checked += 1
        self.assertGreater(checked, 20)
        self.assertEqual(list(self.cls_a.teachers.all()), [self.teacher])
        self.work.refresh_from_db()
        self.assertIsNone(self.work.checked_at)

    def test_lists_show_only_own_classes(self):
        self.make_work(self.other)
        self.assertEqual(self.names("/api/teacher/classes/", "classes"), ["7Б"])
        for query in ("", "?show=all"):
            data = self.get_json("/api/teacher/works/" + query)
            self.assertEqual([w["student"] for w in data["page"]["items"]], ["Ким Анна"])
            self.assertEqual([c["name"] for c in data["classes"]], ["7Б"])
        self.assertEqual(self.get_json(f"/api/teacher/works/?show=all&class={self.cls_a.pk}")["page"]["items"], [])
        data = self.get_json("/api/teacher/activity/")
        self.assertEqual((len(data["page"]["items"]), data["summary"]["aways"]), (1, 1))
        self.assertEqual([c["name"] for c in data["classes"]], ["7Б"])
        for query in (f"?class={self.cls_a.pk}", f"?student={self.student.pk}"):
            data = self.get_json("/api/teacher/activity/" + query)
            self.assertEqual((data["page"]["items"], data["summary"]["aways"], data["students"]), ([], 0, []))

    def test_archive_shows_only_own_classes(self):
        self.cls_a.archive()
        self.other.archive()
        self.topic.archive()
        data = self.get_json("/api/teacher/archive/")
        self.assertEqual((data["classes"], len(data["students"]), len(data["topics"])), ([], 1, 1))
        self.cls_b.archive()
        self.assertEqual(self.names("/api/teacher/archive/", "classes"), ["7Б"])

    def test_topics_are_shared(self):
        url = f"/api/teacher/topic/{self.topic.pk}/"
        data = self.get_json(url)
        self.assertEqual([c["name"] for c in data["classes"]], ["7А", "7Б"])
        self.assertEqual(self.put_json(url, {**data["topic"], "classes": [self.cls_a.pk]}).status_code, 200)

    def test_new_class_belongs_to_its_author(self):
        pk = self.post_json("/api/teacher/classes/", {"grade": 8, "letter": "A"}).json()["id"]
        self.assertEqual(list(SchoolClass.objects.get(pk=pk).teachers.all()), [self.colleague])
        response = self.post_json("/api/teacher/classes/", {"grade": 7, "letter": "A"})
        self.assertEqual(response.json()["errors"]["__all__"], ["Класс с таким названием уже есть. Его ведёт: teacher."])

    def test_share_and_leave(self):
        self.login_teacher()
        data = self.get_json(self.class_url(self.cls_a))
        self.assertEqual([(t["name"], t["is_me"]) for t in data["teachers"]], [("teacher", True)])
        self.assertEqual([t["name"] for t in data["colleagues"]], ["Анна Ли"])
        self.assertEqual(self.post_json(self.class_url(self.cls_a, "teachers/"), {"teacher": self.colleague.pk}).status_code, 200)
        self.assertEqual(self.get_json(self.class_url(self.cls_a))["colleagues"], [])
        me = self.class_url(self.cls_a, f"teachers/{self.teacher.pk}/")
        self.assertEqual(self.client.delete(me).status_code, 200)
        self.assertEqual(self.client.get(self.class_url(self.cls_a)).status_code, 404)

        self.client.force_login(self.colleague)
        self.assertEqual(self.names("/api/teacher/classes/", "classes"), ["7А", "7Б"])
        self.assertEqual(self.client.get(f"/api/teacher/work/{self.work.pk}/").status_code, 200)

    def test_class_keeps_a_teacher_who_can_log_in(self):
        self.login_teacher()
        self.colleague.is_active = False
        self.colleague.save()
        self.cls_a.teachers.add(self.colleague)
        self.assertEqual(self.client.delete(self.class_url(self.cls_a, f"teachers/{self.teacher.pk}/")).status_code, 409)
        self.assertEqual(self.client.delete(self.class_url(self.cls_a, f"teachers/{self.colleague.pk}/")).status_code, 200)
        for teacher in (self.colleague.pk, 0, "", None):
            response = self.post_json(self.class_url(self.cls_a, "teachers/"), {"teacher": teacher})
            self.assertEqual(response.status_code, 404)

    def test_student_moves_only_between_own_classes(self):
        form = {"last_name": "Ким", "first_name": "Анна", "school_class": self.cls_a.pk, "pin": "4321"}
        url = f"/api/teacher/student/{self.other.pk}/"
        self.assertIn("school_class", self.put_json(url, form).json()["errors"])
        self.cls_a.teachers.add(self.colleague)
        self.assertEqual(self.put_json(url, form).status_code, 200)
        self.assertEqual(Student.objects.get(pk=self.other.pk).school_class, self.cls_a)

    def test_shareclasses(self):
        def share(*args):
            call_command("shareclasses", *args, stdout=StringIO())

        self.cls_a.archive()
        share("--to", "anna", "--from", "teacher")
        self.assertEqual(self.colleague.classes.count(), 2)
        self.assertEqual(self.teacher.classes.count(), 1)
        self.cls_a.teachers.clear()
        share("--to", "teacher")
        self.assertEqual(list(self.teacher.classes.all()), [self.cls_a])
        with self.assertRaises(CommandError):
            share("--to", "nobody")
