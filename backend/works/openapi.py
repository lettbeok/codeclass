"""Описание адресов из urls.py для Swagger."""
from core.openapi import (
    ANY, BOOL, CLASS_ID, INT, OPTION, PAGE, STR, STUDENT, TEACHER, TIME, arr, enum,
    extend, note, null, obj, op, page, ref,
)
from people.openapi import CLASSES


LEARN, REVIEW = "Ученик: темы и задачи", "Учитель: проверка работ"
CODE = note(STR, "Код программы", example="print(int(input()) + int(input()))")
OUTPUTS = {
    "type": "object", "description": "Вывод программы на каждом тесте: {id теста: {out, error}}",
    "additionalProperties": obj(("out", "error"), out=STR, error=STR), "example": {"1": {"out": "5", "error": ""}}}
WORK_STATE = obj(submitted_at=null(TIME), checked=BOOL, score=null(INT), max_score=INT, passed=INT, total=INT, is_solved=BOOL,
                 comment=note(STR, "Пусто, пока учитель не проверил работу"))
WORK_ROW = obj(id=INT, student=STR, student_archived=BOOL, school_class=STR, task=STR, is_graded=BOOL, submitted_at=null(TIME),
               passed=INT, total=INT, score=null(INT), max_score=INT, checked=BOOL)


SCHEMAS = {
    "WorkState": WORK_STATE,
    "TestResult": obj(("stdin", "expected", "out", "error"), number=INT, ok=BOOL, hidden=BOOL,
                      shown=note(BOOL, "false: тест скрытый, полей stdin, expected, out и error нет"),
                      stdin=STR, expected=STR, out=STR, error=STR),
    "WorkRow": WORK_ROW,
    "Attempt": obj(number=INT, submitted_at=null(TIME), passed=INT, total=INT, score=null(INT), max_score=INT,
                   checked=BOOL, comment=STR, code=STR),
}


PATHS = {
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
    "teacher/class/{pk}/": {
        "get": op(CLASSES, "Журнал класса", TEACHER, extend(
            OPTION, teachers=arr(extend(OPTION, is_me=BOOL)),
            colleagues=note(arr(OPTION), "Учителя, которым можно открыть класс"), tasks=arr(extend(
            OPTION, max_score=INT, is_archived=BOOL)), students=arr(extend(
            OPTION, last_name=STR, first_name=STR, pin=STR, is_locked=BOOL,
            works=note(arr(null(obj(id=INT, score=null(INT), max_score=INT, checked=BOOL))), "В том же порядке, что tasks")))),
            errors=[404]),
        "delete": op(CLASSES, "Убрать класс в архив вместе с учениками, работы остаются", TEACHER, ref("Ok"), errors=[404])},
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
}
