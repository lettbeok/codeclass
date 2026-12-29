"""Порядок в коде: приложения не зависят друг от друга по кругу."""
import ast

from django.conf import settings
from django.test import SimpleTestCase


class StructureTests(SimpleTestCase):
    def test_apps_use_only_apps_listed_before_them(self):
        """Порядок задан в config/settings.py: LOCAL_APPS. Если тест упал, перенесите код в приложение,
        которое стоит позже, а не добавляйте обратную связь."""
        apps = settings.LOCAL_APPS
        for number, app in enumerate(apps):
            allowed = {*apps[:number + 1]}
            for path in (settings.BASE_DIR / app).rglob("*.py"):
                if {"migrations", "tests"} & {*path.parts}:      # тест может проверять сайт целиком
                    continue
                for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                    names = [a.name for a in node.names] if isinstance(node, ast.Import) else (
                        [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level else [])
                    for name in {n.split(".")[0] for n in names} & {*apps, "school"}:
                        self.assertIn(name, allowed, f"{path.relative_to(settings.BASE_DIR)}: {app} не может использовать {name}")
