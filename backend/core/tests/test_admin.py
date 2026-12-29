"""Админка Django: кто может войти и открываются ли все таблицы."""
from django.contrib import admin
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from activity.models import Event
from people.models import Student, Teacher
from works.models import Attempt, Work

from .base import SchoolTestCase

PASSWORD = "long-test-pass-1"


class AdminTests(SchoolTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.plain = Teacher.objects.create_user("plain", password=PASSWORD)

    def login(self, username, **extra):
        return self.client.post("/admin/login/?next=/admin/", {"username": username, "password": PASSWORD}, **extra)

    def test_only_superuser(self):
        self.assertContains(self.login("plain"), "только суперпользователь")
        self.client.force_login(self.plain)
        self.assertRedirects(self.client.get("/admin/"), "/admin/login/?next=/admin/")
        self.client.logout()
        self.assertRedirects(self.login("teacher"), "/admin/")

    def test_superuser_without_teacher(self):
        User.objects.create_superuser("root", password=PASSWORD)
        self.assertRedirects(self.login("root"), "/admin/")
        self.assertEqual(self.client.get("/api/teacher/classes/").status_code, 401)

    def test_only_from_this_computer(self):
        other = {"REMOTE_ADDR": "192.168.1.20"}
        self.assertEqual(self.login("teacher", **other).status_code, 403)
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get("/admin/", follow=True, **other).status_code, 403)
        self.assertEqual(self.client.get("/admin/people/student/", follow=True, **other).status_code, 403)

    def test_address_without_slash(self):
        self.assertRedirects(self.client.get("/admin"), "/admin/", status_code=301, target_status_code=302)

    def test_every_table_opens(self):
        self.login_teacher()
        work = Work.objects.create(student=self.student, task=self.graded, checked_by=self.teacher)
        Attempt.objects.create(work=work, number=1)
        Event.objects.create(uuid="00000000-0000-4000-8000-000000000001", student=self.student, kind="tab",
                             started_at=timezone.now())
        self.assertEqual(len(admin.site._registry), 10)
        for model in admin.site._registry:
            name, pk = f"admin:{model._meta.app_label}_{model._meta.model_name}_", model.objects.first().pk
            for url in (reverse(name + "changelist"), reverse(name + "changelist") + "?archived_at__isempty=1&q=а"
                        if hasattr(model, "archived_at") else reverse(name + "changelist"), reverse(name + "add"),
                        reverse(name + "change", args=[pk]), reverse(name + "delete", args=[pk])):
                with self.subTest(url):
                    self.assertEqual(self.client.get(url).status_code, 200)

    def test_new_teacher_and_password(self):
        self.login_teacher()
        add = {"username": "new", "last_name": "Ким", "first_name": "Анна", "password1": PASSWORD, "password2": PASSWORD}
        self.client.post("/admin/people/teacher/add/", add)
        teacher = Teacher.objects.get(username="new")
        self.assertTrue(teacher.check_password(PASSWORD))
        self.assertFalse(teacher.is_superuser)
        self.client.post(f"/admin/people/teacher/{teacher.pk}/password/", {"password1": "other-pass-22", "password2": "other-pass-22"})
        teacher.refresh_from_db()
        self.assertTrue(teacher.check_password("other-pass-22"))

    def test_edit_and_delete_student(self):
        self.login_teacher()
        url = f"/admin/people/student/{self.other.pk}/"
        self.client.post(url + "change/", {"school_class": self.cls_b.pk, "last_name": "Ли", "first_name": "Анна",
                                           "pin": "1111", "failed_logins": 0})
        self.other.refresh_from_db()
        self.assertEqual((self.other.last_name, self.other.pin), ("Ли", "1111"))
        self.client.post(url + "delete/", {"post": "yes"})
        self.assertFalse(Student.objects.filter(pk=self.other.pk).exists())
