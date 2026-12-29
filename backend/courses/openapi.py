"""Описание адресов из urls.py для Swagger."""
from core.openapi import (
    BOOL, INT, OPTION, PUBLIC, STR, TEACHER, TIME, arr, enum, extend, note, null,
    obj, op, ref,
)
from people.openapi import ACCOUNT, ARCHIVE


COURSES = "Учитель: темы и задачи"
TOPIC_FIELDS = dict(title=STR, order=INT, content=note(STR, "Теория в Markdown"),
                    classes=note(arr(INT), "Кому видна тема. Пустой список: всем"), is_published=BOOL)
TASK_FIELDS = dict(title=STR, kind=enum("practice", "graded"), order=INT, statement=note(STR, "Условие в Markdown"),
                   starter_code=STR, criteria=STR, max_score=note(INT, "", minimum=2, maximum=100), is_published=BOOL)
TEST_FIELDS = dict(stdin=STR, expected=STR, is_hidden=BOOL)


SCHEMAS = {
    # WorkState описан в works/openapi.py. Учителю в списках тем приходит work: null.
    "TaskRow": obj(id=INT, title=STR, is_graded=BOOL, is_published=BOOL, work=null(ref("WorkState"))),
    "TopicInput": obj(("content", "classes", "is_published"), **TOPIC_FIELDS),
    "TopicPage": obj(topic=obj(id=null(INT), **TOPIC_FIELDS), tasks=arr(ref("TaskRow")), classes=arr(ref("Option"))),
    "TaskInput": obj(
        ("starter_code", "criteria", "is_published", "tests"), **TASK_FIELDS,
        tests=arr(obj(("id", "stdin", "is_hidden", "delete"), id=note(INT, "Не указывайте у нового теста"),
                      **TEST_FIELDS, delete=note(BOOL, "true: удалить тест")))),
    "TaskPage": obj(topic=ref("Option"), task=obj(id=null(INT), **TASK_FIELDS, tests=arr(obj(id=INT, **TEST_FIELDS))),
                    kinds=arr(obj(id=STR, name=STR))),
}


PATHS = {
    "teacher/setup/": {"post": op(
        ACCOUNT, "Создать первого учителя. Только с компьютера, где запущен сайт", PUBLIC, ref("Ok"),
        obj(("last_name", "first_name"), last_name=STR, first_name=STR, username=STR, password1=STR, password2=STR),
        errors=[403, 409], form=True)},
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
    "teacher/topic/{pk}/restore/": {"post": op(ARCHIVE, "Вернуть тему вместе с задачами", TEACHER, ref("Ok"),
                                               errors=[404])},
    "teacher/task/{pk}/restore/": {"post": op(ARCHIVE, "Вернуть задачу", TEACHER, ref("Ok"), errors=[404])},
}
