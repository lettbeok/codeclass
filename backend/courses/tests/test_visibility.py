"""Какие темы и задачи видит ученик."""
from core.tests.base import SchoolTestCase
from courses.models import Topic
from works.models import Work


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
