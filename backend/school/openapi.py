"""Описание API в формате OpenAPI, его показывает Swagger на /api/docs/.
Описание пишется вручную. Тесты test_openapi.py падают, если адрес, метод или поле ответа в нём забыли."""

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


# ---------- схемы ----------

OUTPUTS = {
    "type": "object", "description": "Вывод программы на каждом тесте: {id теста: {out, error}}",
    "additionalProperties": obj(("out", "error"), out=STR, error=STR), "example": {"1": {"out": "5", "error": ""}}}
OPTION = obj(id=INT, name=STR)
WORK_STATE = obj(submitted_at=null(TIME), checked=BOOL, score=null(INT), max_score=INT, passed=INT, total=INT, is_solved=BOOL,
                 comment=note(STR, "Пусто, пока учитель не проверил работу"))
WORK_ROW = obj(id=INT, student=STR, student_archived=BOOL, school_class=STR, task=STR, is_graded=BOOL, submitted_at=null(TIME),
               passed=INT, total=INT, score=null(INT), max_score=INT, checked=BOOL)
EVENT = obj(id=INT, kind=enum("copy", "cut", "paste", "tab", "window", "close"), kind_label=STR, started_at=TIME,
            is_away=BOOL, is_suspicious=note(BOOL, "Вставка текста не с этого сайта"), duration_text=STR,
            length=INT, from_site=BOOL, text=STR)
TOPIC_FIELDS = dict(title=STR, order=INT, content=note(STR, "Теория в Markdown"),
                    classes=note(arr(INT), "Кому видна тема. Пустой список: всем"), is_published=BOOL)
TASK_FIELDS = dict(title=STR, kind=enum("practice", "graded"), order=INT, statement=note(STR, "Условие в Markdown"),
                   starter_code=STR, criteria=STR, max_score=note(INT, "", minimum=2, maximum=100), is_published=BOOL)
TEST_FIELDS = dict(stdin=STR, expected=STR, is_hidden=BOOL)

SCHEMAS = {
    "Error": obj(error=note(STR, "Текст для пользователя")),
    "FormError": obj(("test_errors",), error=STR,
                     errors={"type": "object", "additionalProperties": arr(STR), "description": "{поле: [ошибки]}"},
                     test_errors=note(arr({"type": "object"}), "Только у задачи: ошибки по каждому тесту")),
    "Ok": ok(),
    "Saved": ok(id=INT),
    "Option": OPTION,
    "WorkState": WORK_STATE,
    "TaskRow": obj(id=INT, title=STR, is_graded=BOOL, is_published=BOOL, work=null(ref("WorkState"))),
    "TestResult": obj(("stdin", "expected", "out", "error"), number=INT, ok=BOOL, hidden=BOOL,
                      shown=note(BOOL, "false: тест скрытый, полей stdin, expected, out и error нет"),
                      stdin=STR, expected=STR, out=STR, error=STR),
    "WorkRow": WORK_ROW,
    "Attempt": obj(number=INT, submitted_at=null(TIME), passed=INT, total=INT, score=null(INT), max_score=INT,
                   checked=BOOL, comment=STR, code=STR),
    "Event": EVENT,
    "EventRow": extend(EVENT, student=STR, school_class=STR, place=STR, is_theory=BOOL),
    "EventSummary": obj(copies=INT, pastes=INT, outside=note(INT, "Вставки не с этого сайта"), aways=INT,
                        away_time=null(NUM)),
    "TopicInput": obj(("content", "classes", "is_published"), **TOPIC_FIELDS),
    "TopicPage": obj(topic=obj(id=null(INT), **TOPIC_FIELDS), tasks=arr(ref("TaskRow")), classes=arr(ref("Option"))),
    "TaskInput": obj(
        ("starter_code", "criteria", "is_published", "tests"), **TASK_FIELDS,
        tests=arr(obj(("id", "stdin", "is_hidden", "delete"), id=note(INT, "Не указывайте у нового теста"),
                      **TEST_FIELDS, delete=note(BOOL, "true: удалить тест")))),
    "TaskPage": obj(topic=ref("Option"), task=obj(id=null(INT), **TASK_FIELDS, tests=arr(obj(id=INT, **TEST_FIELDS))),
                    kinds=arr(obj(id=STR, name=STR))),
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


LOGIN, LEARN, ACCOUNT, CLASSES, COURSES, ARCHIVE, REVIEW, LOG = (
    "Ученик: вход", "Ученик: темы и задачи", "Учитель: вход", "Учитель: классы и ученики",
    "Учитель: темы и задачи", "Учитель: архив", "Учитель: проверка работ", "Журнал действий")
CODE = note(STR, "Код программы", example="print(int(input()) + int(input()))")
CLASS_ID, PAGE = ("class", INT), ("page", INT)

PATHS = {
    # ученик: school/urls/student.py
    "session/": {"get": op(LOGIN, "Кто сейчас на сайте", PUBLIC, obj(
        student=null(obj(id=INT, name=STR, school_class=STR)), teacher=null(obj(name=STR, username=STR)),
        configured=note(BOOL, "Создан ли первый учитель")))},
    "classes/": {"get": op(LOGIN, "Классы для страницы входа", PUBLIC, obj(classes=arr(ref("Option"))))},
    "students/{class_id}/": {"get": op(LOGIN, "Ученики класса для страницы входа", PUBLIC,
                                       obj(students=arr(ref("Option"))))},
    "login/": {"post": op(LOGIN, "Вход ученика по ПИН-коду", PUBLIC, ref("Ok"),
                          obj(student=INT, pin=note(STR, "4 цифры", example="1234")), errors=[400])},
    "logout/": {"post": op(LOGIN, "Выход ученика", PUBLIC, ref("Ok"))},
    "topics/": {"get": op(LEARN, "Темы и задачи ученика", STUDENT, obj(topics=arr(obj(
        id=INT, title=STR, done=note(INT, "Сколько задач сдано"), tasks=arr(ref("TaskRow"))))))},
    "topic/{pk}/": {"get": op(LEARN, "Тема с теорией", ANY, obj(
        id=INT, title=STR, content=note(STR, "HTML"), preview=note(BOOL, "Смотрит учитель"),
        tasks=arr(ref("TaskRow"))), errors=[404])},
    "task/{pk}/": {"get": op(LEARN, "Задача. Для ученика создаёт работу, если её ещё нет", ANY, obj(
        id=INT, title=STR, is_graded=BOOL, topic=ref("Option"), statement=note(STR, "HTML"), criteria=STR,
        preview=BOOL, locked=note(BOOL, "Работа на оценивание уже сдана"), work=null(ref("WorkState")), code=STR,
        starter=STR, examples=arr(obj(stdin=STR, expected=STR)), tests=arr(obj(id=INT, stdin=STR, hidden=BOOL))),
        errors=[404])},
    "scores/": {"get": op(LEARN, "Баллы ученика", STUDENT, obj(
        works=arr(extend(WORK_STATE, id=INT, can_open=note(BOOL, "false: задача скрыта или в архиве"), task=ref("Option"),
                         topic=STR))))},
    "task/{pk}/draft/": {"post": op(LEARN, "Сохранить черновик", STUDENT, obj(
        saved=note(BOOL, "false: задачу не открывали или работа уже сдана")), obj(code=CODE), errors=[404])},
    "task/{pk}/check/": {"post": op(
        LEARN, "Проверить без сохранения: ученику примеры, учителю все тесты", ANY,
        obj(results=arr(ref("TestResult"))), obj(outputs=OUTPUTS), errors=[404])},
    "task/{pk}/submit/": {"post": op(LEARN, "Сдать работу", STUDENT, obj(
        results=arr(ref("TestResult")), passed=INT, total=INT, score=note(null(INT), "Только у работ на оценивание")),
        obj(code=CODE, outputs=OUTPUTS), errors=[404, 409])},
    "event/": {"post": op(LOG, "Записать действие ученика", STUDENT, ref("Ok"), obj(
        ("uuid", "task", "ago", "duration", "text", "length", "fromSite"),
        kind=note(enum("copy", "cut", "paste", "tab", "window", "close", "opened"),
                  "opened: ученик снова открыл задачу, uuid не нужен"),
        uuid={"type": "string", "format": "uuid"}, topic=INT, task=null(INT),
        ago=note(NUM, "Сколько секунд назад"), duration=note(NUM, "Секунды"), text=STR, length=INT,
        fromSite=BOOL), errors=[400])},

    # учитель: school/urls/teacher.py
    "teacher/setup/": {"post": op(
        ACCOUNT, "Создать первого учителя. Только с компьютера, где запущен сайт", PUBLIC, ref("Ok"),
        obj(("last_name", "first_name"), last_name=STR, first_name=STR, username=STR, password1=STR, password2=STR),
        errors=[403, 409], form=True)},
    "teacher/login/": {"post": op(ACCOUNT, "Вход учителя", PUBLIC, ref("Ok"), obj(username=STR, password=STR),
                                  errors=[400, 429])},
    "teacher/logout/": {"post": op(ACCOUNT, "Выход учителя", PUBLIC, ref("Ok"))},
    "teacher/classes/": {
        "get": op(CLASSES, "Классы учителя", TEACHER, obj(
            grades=note(arr(INT), "Цифры для нового класса"), letters=note(arr(STR), "Буквы для нового класса"),
            classes=arr(extend(OPTION, students=note(INT, "Число учеников"))))),
        "post": op(CLASSES, "Создать класс", TEACHER, ref("Saved"), obj(grade=note(INT, "", example=7), letter=note(STR, "", example="A")), form=True)},
    "teacher/class/{pk}/": {
        "get": op(CLASSES, "Журнал класса", TEACHER, extend(
            OPTION, teachers=arr(extend(OPTION, is_me=BOOL)),
            colleagues=note(arr(OPTION), "Учителя, которым можно открыть класс"), tasks=arr(extend(
            OPTION, max_score=INT, is_archived=BOOL)), students=arr(extend(
            OPTION, last_name=STR, first_name=STR, pin=STR, is_locked=BOOL,
            works=note(arr(null(obj(id=INT, score=null(INT), max_score=INT, checked=BOOL))), "В том же порядке, что tasks")))),
            errors=[404]),
        "delete": op(CLASSES, "Убрать класс в архив вместе с учениками, работы остаются", TEACHER, ref("Ok"), errors=[404])},
    "teacher/class/{pk}/students/": {"post": op(CLASSES, "Добавить ученика, ПИН-код придумает сайт", TEACHER, ref("Saved"),
                                                obj(last_name=STR, first_name=STR), errors=[404], form=True)},
    "teacher/class/{pk}/teachers/": {"post": op(CLASSES, "Открыть класс другому учителю", TEACHER, ref("Ok"),
                                                obj(teacher=note(INT, "id из colleagues")), errors=[404])},
    "teacher/class/{pk}/teachers/{teacher_id}/": {"delete": op(
        CLASSES, "Убрать учителя из класса. 409: он единственный", TEACHER, ref("Ok"), errors=[404, 409])},
    "teacher/student/{pk}/": {
        "put": op(CLASSES, "Изменить ученика и снять блокировку входа", TEACHER, ok(school_class=INT),
                  obj(last_name=STR, first_name=STR, school_class=INT, pin=note(STR, "4 цифры")),
                  errors=[404], form=True),
        "delete": op(CLASSES, "Убрать ученика в архив, работы остаются", TEACHER, ref("Ok"), errors=[404])},
    "teacher/topics/": {"get": op(COURSES, "Все темы", TEACHER, obj(topics=arr(obj(
        id=INT, title=STR, order=INT, is_published=BOOL, classes=arr(STR), tasks=arr(ref("TaskRow"))))))},
    "teacher/topic/new/": {
        "get": op(COURSES, "Пустая форма темы", TEACHER, ref("TopicPage")),
        "post": op(COURSES, "Создать тему", TEACHER, ref("Saved"), ref("TopicInput"), form=True)},
    "teacher/topic/{pk}/": {
        "get": op(COURSES, "Тема для редактирования", TEACHER, ref("TopicPage"), errors=[404]),
        "put": op(COURSES, "Сохранить тему", TEACHER, ref("Saved"), ref("TopicInput"), errors=[404], form=True),
        "delete": op(COURSES, "Убрать тему в архив вместе с задачами, работы остаются", TEACHER, ref("Ok"), errors=[404])},
    "teacher/topic/{topic_id}/task/new/": {
        "get": op(COURSES, "Пустая форма задачи", TEACHER, ref("TaskPage"), errors=[404]),
        "post": op(COURSES, "Создать задачу", TEACHER, ref("Saved"), ref("TaskInput"), errors=[404], form=True)},
    "teacher/task/{pk}/": {
        "get": op(COURSES, "Задача для редактирования", TEACHER, ref("TaskPage"), errors=[404]),
        "put": op(COURSES, "Сохранить задачу и её тесты", TEACHER, ref("Saved"), ref("TaskInput"),
                  errors=[404], form=True),
        "delete": op(COURSES, "Убрать задачу в архив, работы остаются", TEACHER, ref("Ok"), errors=[404])},
    "teacher/archive/": {"get": op(ARCHIVE, "Всё, что можно вернуть из архива", TEACHER, obj(
        classes=arr(extend(OPTION, archived_at=TIME, students=note(INT, "Сколько учеников вернётся вместе с классом"))),
        students=arr(extend(OPTION, archived_at=TIME, school_class=STR)),
        topics=arr(extend(OPTION, archived_at=TIME, tasks=note(INT, "Сколько задач вернётся вместе с темой"))),
        tasks=arr(extend(OPTION, archived_at=TIME, topic=STR))))},
    "teacher/class/{pk}/restore/": {"post": op(ARCHIVE, "Вернуть класс вместе с учениками. 409: название занято", TEACHER,
                                               ref("Ok"), errors=[404, 409])},
    "teacher/student/{pk}/restore/": {"post": op(ARCHIVE, "Вернуть ученика. 409: в классе есть такой же", TEACHER,
                                                 ref("Ok"), errors=[404, 409])},
    "teacher/topic/{pk}/restore/": {"post": op(ARCHIVE, "Вернуть тему вместе с задачами", TEACHER, ref("Ok"),
                                               errors=[404])},
    "teacher/task/{pk}/restore/": {"post": op(ARCHIVE, "Вернуть задачу", TEACHER, ref("Ok"), errors=[404])},
    "teacher/works/": {"get": op(REVIEW, "Сданные работы", TEACHER, obj(
        page=page(ref("WorkRow")), classes=arr(ref("Option"))),
        query=[CLASS_ID, ("show", note(enum("all"), "all: вместе с проверенными и упражнениями")), PAGE])},
    "teacher/work/{pk}/": {
        "get": op(REVIEW, "Работа ученика", TEACHER, extend(
            WORK_ROW, topic=STR, opened_at=TIME, attempts=INT, statement=note(STR, "HTML"), criteria=STR,
            auto_score=null(INT), comment=STR, code=STR, tests=arr(obj(id=INT, stdin=STR)),
            events=arr(ref("Event")), summary=ref("EventSummary"),
            history=note(arr(ref("Attempt")), "Последние 30 сдач, новые сверху")), errors=[404]),
        "put": op(REVIEW, "Поставить балл", TEACHER, ref("Ok"), obj(
            ("comment",), teacher_score=note(INT, "От 1 до max_score работы", minimum=1), comment=STR),
            errors=[404, 409], form=True)},
    "teacher/work/{pk}/return/": {"post": op(REVIEW, "Вернуть работу ученику, баллы сбрасываются", TEACHER, ref("Ok"),
                                             errors=[404])},
    "teacher/work/{pk}/recheck/": {"post": op(REVIEW, "Перепроверить тестами в браузере учителя", TEACHER, obj(
        results=arr(ref("TestResult")), passed=INT, total=INT, score=null(INT),
        changed=note(BOOL, "Результат отличается от прежнего")), obj(outputs=OUTPUTS), errors=[404])},
    "teacher/activity/": {"get": op(LOG, "Журнал действий учеников", TEACHER, obj(
        page=page(ref("EventRow")), summary=ref("EventSummary"), classes=arr(ref("Option")),
        students=arr(ref("Option"))),
        query=[CLASS_ID, ("student", INT), ("kind", enum("paste", "copy", "away")), PAGE])},
}

DESCRIPTION = """\
Вход хранится в сессии (cookie `sessionid`). Чтобы вызывать закрытые адреса отсюда, сначала выполните
`POST /api/teacher/login/` или `POST /api/login/`.

Запросы, меняющие данные, несут заголовок `X-CSRFToken`. На этой странице он добавляется сам, без него ответ 403.
"""


def build():
    paths = {}
    for url, methods in PATHS.items():
        ids = [part.split("}")[0] for part in url.split("{")[1:]]
        path_params = [{"name": name, "in": "path", "required": True, "schema": INT} for name in ids]
        paths["/api/" + url] = {**({"parameters": path_params} if ids else {}), **methods}
    return {
        "openapi": "3.1.0",
        "info": {"title": "CodeClass API", "version": "1.0", "description": DESCRIPTION},
        "tags": [{"name": t} for t in (LOGIN, LEARN, ACCOUNT, CLASSES, COURSES, ARCHIVE, REVIEW, LOG)],
        "paths": paths,
        "components": {
            "schemas": SCHEMAS,
            "securitySchemes": {"session": {"type": "apiKey", "in": "cookie", "name": "sessionid"}}},
    }
