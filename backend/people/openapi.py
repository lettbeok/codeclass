"""Описание адресов из urls.py для Swagger."""
from core.openapi import (
    BOOL,
    INT,
    OPTION,
    PUBLIC,
    STR,
    TEACHER,
    arr,
    extend,
    note,
    null,
    obj,
    ok,
    op,
    ref,
)

LOGIN, ACCOUNT, CLASSES = "Ученик: вход", "Учитель: вход", "Учитель: классы и ученики"
ARCHIVE = "Учитель: архив"


PATHS = {
    "session/": {"get": op(LOGIN, "Кто сейчас на сайте", PUBLIC, obj(
        student=null(obj(id=INT, name=STR, school_class=STR)), teacher=null(obj(name=STR, username=STR)),
        configured=note(BOOL, "Создан ли первый учитель")))},
    "classes/": {"get": op(LOGIN, "Классы для страницы входа", PUBLIC, obj(classes=arr(ref("Option"))))},
    "students/{class_id}/": {"get": op(LOGIN, "Ученики класса для страницы входа", PUBLIC,
                                       obj(students=arr(ref("Option"))))},
    "login/": {"post": op(LOGIN, "Вход ученика по ПИН-коду", PUBLIC, ref("Ok"),
                          obj(student=INT, pin=note(STR, "4 цифры", example="1234")), errors=[400])},
    "logout/": {"post": op(LOGIN, "Выход ученика", PUBLIC, ref("Ok"))},
    "teacher/login/": {"post": op(ACCOUNT, "Вход учителя", PUBLIC, ref("Ok"), obj(username=STR, password=STR),
                                  errors=[400, 429])},
    "teacher/logout/": {"post": op(ACCOUNT, "Выход учителя", PUBLIC, ref("Ok"))},
    "teacher/classes/": {
        "get": op(CLASSES, "Классы учителя", TEACHER, obj(
            grades=note(arr(INT), "Цифры для нового класса"), letters=note(arr(STR), "Буквы для нового класса"),
            classes=arr(extend(OPTION, students=note(INT, "Число учеников"))))),
        "post": op(CLASSES, "Создать класс", TEACHER, ref("Saved"), obj(grade=note(INT, "", example=7), letter=note(STR, "", example="A")), form=True)},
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
    "teacher/class/{pk}/restore/": {"post": op(ARCHIVE, "Вернуть класс вместе с учениками. 409: название занято", TEACHER,
                                               ref("Ok"), errors=[404, 409])},
    "teacher/student/{pk}/restore/": {"post": op(ARCHIVE, "Вернуть ученика. 409: в классе есть такой же", TEACHER,
                                                 ref("Ok"), errors=[404, 409])},
}
