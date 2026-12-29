import re

from django.test import override_settings
from django.urls import get_resolver
from django.utils import timezone

from activity.models import Event
from core import openapi
from people.models import Teacher
from works.models import Work
from works.services import submit

from .base import SchoolTestCase

PATHS, SCHEMAS = openapi.collect("PATHS"), openapi.collect("SCHEMAS")
METHODS = ("get", "post", "put", "delete")
DOCS = {"docs/", "openapi.json"}


def api_routes(patterns, prefix=""):
    for p in patterns:
        route = prefix + str(p.pattern)
        yield from api_routes(p.url_patterns, route) if hasattr(p, "url_patterns") else [route]


def problems(schema, value, where="ответ"):
    """Чем ответ отличается от описания. Лишние поля тоже ошибка: значит, их забыли описать."""
    if "$ref" in schema:
        return problems(SCHEMAS[schema["$ref"].split("/")[-1]], value, where)
    if "anyOf" in schema:
        found = [problems(s, value, where) for s in schema["anyOf"]]
        return [] if [] in found else found[0]
    kinds = {"integer": int, "number": (int, float), "string": str, "boolean": bool, "array": list,
             "object": dict, "null": type(None)}
    kind = schema["type"]
    if not isinstance(value, kinds[kind]) or (isinstance(value, bool) and kind != "boolean"):
        return [f"{where}: {value!r}, а описан {kind}"]
    if "enum" in schema and value not in schema["enum"]:
        return [f"{where}: значения {value!r} нет в описании"]
    if kind == "array":
        return [p for i, x in enumerate(value) for p in problems(schema["items"], x, f"{where}[{i}]")]
    if kind == "object" and "properties" in schema:
        fields = schema["properties"]
        return ([f"{where}: нет поля {f}" for f in schema["required"] if f not in value]
                + [f"{where}: поле {f} не описано" for f in value if f not in fields]
                + [p for f in value if f in fields for p in problems(fields[f], value[f], f"{where}.{f}")])
    return []


class OpenApiTests(SchoolTestCase):
    def test_every_address_and_method_is_described(self):
        routes = set(api_routes(p for p in get_resolver().url_patterns if str(p.pattern) == "api/"))
        described = {"api/" + url for url in PATHS}
        self.assertEqual({re.sub(r"<int:(\w+)>", r"{\1}", r) for r in routes} - {"api/" + d for d in DOCS}, described)
        for url, operations in PATHS.items():
            for method in METHODS:
                # Без входа представление ничего не меняет, а на чужой метод отвечает 405.
                response = getattr(self.client, method)("/api/" + re.sub(r"{\w+}", "0", url))
                self.assertEqual(response.status_code != 405, method in operations, f"{method} {url}")

    def call(self, method, url, data=None, status=200, ids=None, query=""):
        """Запрос к API и сверка ответа с описанием."""
        address = "/api/" + url.format(**ids or {}) + query
        response = self.client.get(address) if method == "get" else self.post_json(address, data, method)
        self.assertEqual(response.status_code, status, f"{method} {url}")
        schema = PATHS[url][method]["responses"][str(status)]["content"]["application/json"]["schema"]
        self.assertEqual(problems(schema, response.json()), [], f"{method} {url}")
        return response.json()

    def test_student_responses(self):
        self.graded.criteria = "Критерий"
        self.graded.save()
        ids = {"ids": {"pk": self.graded.pk, "class_id": self.cls_a.pk}}
        outputs = self.outputs(self.graded, "1", "secret-out")
        self.call("post", "login/", {}, 400, **ids)
        self.call("get", "topics/", status=401, **ids)
        self.call("post", "login/", {"student": self.student.pk, "pin": "1234"}, **ids)
        for url in ("session/", "classes/", "students/{class_id}/", "task/{pk}/"):
            self.call("get", url, **ids)
        self.call("post", "task/{pk}/draft/", {"code": "1"}, **ids)
        self.call("post", "task/{pk}/check/", {"outputs": outputs}, **ids)
        self.call("post", "task/{pk}/submit/", {"code": "1", "outputs": outputs}, **ids)
        self.call("post", "task/{pk}/submit/", {"code": "1", "outputs": outputs}, 409, **ids)
        for url in ("topics/", "scores/", "task/{pk}/"):
            self.call("get", url, **ids)
        self.call("get", "topic/{pk}/", ids={"pk": self.topic.pk})
        self.call("post", "event/", {"kind": "opened", "topic": self.topic.pk}, **ids)
        self.call("post", "event/", {"kind": "bad"}, 400, **ids)
        self.call("post", "logout/", **ids)

    def test_teacher_responses(self):
        work = Work.objects.create(student=self.student, task=self.graded, submitted_at=timezone.now(), passed=1, total=2)
        for number, task in enumerate((self.graded, None)):
            Event.objects.create(uuid=f"00000000-0000-4000-8000-00000000000{number}", student=self.student, topic=self.topic,
                                 task=task, kind=Event.TAB, started_at=timezone.now(), duration=2.5)
        none = {"ids": {}}
        self.call("post", "teacher/login/", {"username": "teacher", "password": "no"}, 400, **none)
        self.call("post", "teacher/login/", {"username": "teacher", "password": "long-test-pass-1"}, **none)
        self.call("post", "teacher/setup/", {}, 409, **none)
        for url in ("session/", "teacher/classes/", "teacher/topics/", "teacher/topic/new/", "teacher/works/"):
            self.call("get", url, **none)
        self.call("get", "teacher/activity/", ids={}, query=f"?class={self.cls_a.pk}")

        school_class, topic, task = ({"ids": {"pk": x.pk}} for x in (self.cls_a, self.topic, self.graded))
        self.call("post", "teacher/classes/", {"grade": 8, "letter": "A"}, **none)
        self.call("post", "teacher/classes/", {"grade": 8, "letter": "A"}, 400, **none)
        self.call("get", "teacher/class/{pk}/", **school_class)
        colleague = Teacher.objects.create_user("colleague")
        self.assertTrue(self.call("get", "teacher/class/{pk}/", **school_class)["colleagues"])
        self.call("post", "teacher/class/{pk}/teachers/", {"teacher": colleague.pk}, **school_class)
        for teacher, status in ((colleague, 200), (self.teacher, 409)):
            self.call("delete", "teacher/class/{pk}/teachers/{teacher_id}/", status=status,
                      ids={"pk": self.cls_a.pk, "teacher_id": teacher.pk})
        for status in (200, 400):
            self.call("post", "teacher/class/{pk}/students/", {"last_name": "Ли", "first_name": "Анна"}, status, **school_class)
        self.call("put", "teacher/student/{pk}/", {"last_name": "А", "first_name": "Б", "school_class": self.cls_a.pk,
                                                 "pin": "1111"}, ids={"pk": self.student.pk})
        form = self.call("get", "teacher/topic/{pk}/", **topic)["topic"]
        self.call("put", "teacher/topic/{pk}/", form, **topic)
        self.call("get", "teacher/topic/{topic_id}/task/new/", ids={"topic_id": self.topic.pk})
        form = self.call("get", "teacher/task/{pk}/", **task)["task"]
        self.call("put", "teacher/task/{pk}/", form, **task)
        self.call("put", "teacher/task/{pk}/", {**form, "title": "", "tests": [{"expected": ""}]}, 400, **task)
        self.call("get", "topic/{pk}/", **topic)
        self.call("get", "task/{pk}/", **task)

        ids = {"ids": {"pk": work.pk}}
        self.call("get", "teacher/work/{pk}/", **ids)
        self.call("post", "teacher/work/{pk}/recheck/", {"outputs": self.outputs(self.graded, "1", "x")}, **ids)
        self.call("put", "teacher/work/{pk}/", {"teacher_score": 7, "comment": ""}, **ids)
        self.call("post", "teacher/work/{pk}/return/", **ids)
        submit(self.student, self.graded, "1", {})
        self.assertTrue(self.call("get", "teacher/work/{pk}/", **ids)["history"])
        self.call("post", "teacher/work/{pk}/return/", **ids)
        self.call("put", "teacher/work/{pk}/", {"teacher_score": 7}, 409, **ids)
        self.call("get", "teacher/work/{pk}/", status=404, ids={"pk": 0})
        for url, item in (("teacher/task/{pk}/", task), ("teacher/topic/{pk}/", topic),
                          ("teacher/student/{pk}/", {"ids": {"pk": self.student.pk}}), ("teacher/class/{pk}/", school_class)):
            self.call("delete", url, **item)
            archive = self.call("get", "teacher/archive/", **none)
            self.assertEqual(sum(map(len, archive.values())), 1)
            self.call("post", url + "restore/", **item)
        self.call("post", "teacher/logout/", **none)

    def test_swagger_only_for_development(self):
        for url in ("/api/docs/", "/api/openapi.json"):
            self.assertEqual(self.client.get(url).status_code, 404)
            with override_settings(DEBUG=True):
                self.assertEqual(self.client.get(url).status_code, 200)
