"""Описание API в формате OpenAPI, его показывает Swagger на /api/docs/.
Описание пишется вручную: у каждого приложения свой openapi.py с PATHS и SCHEMAS, здесь они собираются вместе.
Тесты core/tests/test_openapi.py падают, если адрес, метод или поле ответа забыли описать."""
from importlib import import_module

from django.conf import settings

# ---------- сокращения ----------

INT, NUM, STR, BOOL = ({"type": t} for t in ("integer", "number", "string", "boolean"))
TIME = {"type": "string", "format": "date-time"}


def ref(name):
    return {"$ref": f"#/components/schemas/{name}"}


def arr(items):
    return {"type": "array", "items": items}


def null(schema):
    return {"anyOf": [schema, {"type": "null"}]}


def enum(*values):
    return {"type": "string", "enum": list(values)}


def note(schema, text, **extra):
    return {**schema, "description": text, **extra}


def obj(optional=(), **fields):
    """Объект: обязательны все поля, кроме перечисленных в optional."""
    return {"type": "object", "properties": fields, "required": [f for f in fields if f not in optional]}


def extend(base, **fields):
    return obj(**base["properties"], **fields)


def page(items):
    return obj(items=arr(items), number=INT, pages=INT)


def ok(**fields):
    return obj(ok=BOOL, **fields)


# ---------- общие схемы и параметры ----------

OPTION = obj(id=INT, name=STR)
CLASS_ID, PAGE = ("class", INT), ("page", INT)
SCHEMAS = {
    "Error": obj(error=note(STR, "Текст для пользователя")),
    "FormError": obj(("test_errors",), error=STR,
                     errors={"type": "object", "additionalProperties": arr(STR), "description": "{поле: [ошибки]}"},
                     test_errors=note(arr({"type": "object"}), "Только у задачи: ошибки по каждому тесту")),
    "Ok": ok(),
    "Saved": ok(id=INT),
    "Option": OPTION,
}


# ---------- адреса ----------

PUBLIC, STUDENT, TEACHER = "без входа", "ученик", "учитель"
ANY = "ученик или учитель"      # учитель открывает тему и задачу для просмотра
ERRORS = {400: "Неверные данные", 401: "Нужно войти", 403: "Нет прав", 404: "Не найдено",
          409: "Действие уже невозможно", 429: "Слишком много попыток"}


def op(tag, summary, who, response, body=None, errors=(), form=False, query=()):
    """form: при ошибке 400 приходят ошибки полей."""
    codes = set(errors) | ({401} if who != PUBLIC else set()) | ({400} if form else set())
    result = {
        "tags": [tag], "summary": summary, "description": f"Доступ: {who}.",
        "security": [] if who == PUBLIC else [{"session": []}],
        "responses": {"200": _json("Успешно", response), **{
            str(code): _json(ERRORS[code], ref("FormError" if form and code == 400 else "Error"))
            for code in sorted(codes)}}}
    if body:
        result["requestBody"] = {"required": True, "content": {"application/json": {"schema": body}}}
    if query:
        result["parameters"] = [{"name": name, "in": "query", "schema": schema} for name, schema in query]
    return result


def _json(text, schema):
    return {"description": text, "content": {"application/json": {"schema": schema}}}


DESCRIPTION = """\
Вход хранится в сессии (cookie `sessionid`). Чтобы вызывать закрытые адреса отсюда, сначала выполните
`POST /api/teacher/login/` или `POST /api/login/`.

Запросы, меняющие данные, несут заголовок `X-CSRFToken`. На этой странице он добавляется сам, без него ответ 403.
"""


def collect(name):
    """Объединяет словари name (PATHS или SCHEMAS) из openapi.py всех приложений."""
    result = {}
    for app in settings.LOCAL_APPS:
        result.update(getattr(import_module(f"{app}.openapi"), name, {}))
    return result


def build():
    paths, tags = {}, {}
    for url, methods in collect("PATHS").items():
        tags.update((tag, None) for method in methods.values() for tag in method["tags"])      # словарь помнит порядок
        ids = [part.split("}")[0] for part in url.split("{")[1:]]
        path_params = [{"name": name, "in": "path", "required": True, "schema": INT} for name in ids]
        paths["/api/" + url] = {**({"parameters": path_params} if ids else {}), **methods}
    return {
        "openapi": "3.1.0",
        "info": {"title": "CodeClass API", "version": "1.0", "description": DESCRIPTION},
        "tags": [{"name": tag} for tag in tags],
        "paths": paths,
        "components": {
            "schemas": collect("SCHEMAS"),
            "securitySchemes": {"session": {"type": "apiKey", "in": "cookie", "name": "sessionid"}}},
    }
