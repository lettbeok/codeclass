import tempfile
from pathlib import Path

from django.test import Client, TestCase, override_settings


class SpaTests(TestCase):
    def test_pages_are_drawn_by_frontend(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "dist").mkdir()
            (Path(folder) / "dist" / "index.html").write_text("<div id=app></div>", encoding="utf-8")
            with override_settings(FRONTEND_DIR=Path(folder)):
                for url in ("/", "/task/1/", "/teacher/works/?show=all"):
                    self.assertContains(self.client.get(url), "id=app")

    def test_not_built(self):
        with tempfile.TemporaryDirectory() as folder, override_settings(FRONTEND_DIR=Path(folder)):
            self.assertContains(self.client.get("/"), "npm run build", status_code=503)

    def test_unknown_api_address_is_json(self):
        response = self.client.get("/api/nothing/")
        self.assertEqual(response.status_code, 404)
        self.assertIn("error", response.json())

    def test_csrf(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post("/api/login/", "{}", content_type="application/json")
        self.assertEqual(response.status_code, 403)
        self.assertIn("error", response.json())
        token = client.get("/api/session/").cookies["csrftoken"].value
        response = client.post("/api/login/", "{}", content_type="application/json", headers={"X-CSRFToken": token})
        self.assertEqual(response.status_code, 400)
