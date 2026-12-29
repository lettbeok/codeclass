"""Вход ученика."""
from core.tests.base import SchoolTestCase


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
