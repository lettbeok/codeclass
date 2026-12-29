"""Описание адресов из urls.py для Swagger."""
from core.openapi import (
    BOOL, CLASS_ID, INT, NUM, PAGE, STR, STUDENT, TEACHER, TIME, arr, enum, extend,
    note, null, obj, op, page, ref,
)


LOG = "Журнал действий"
EVENT = obj(id=INT, kind=enum("copy", "cut", "paste", "tab", "window", "close"), kind_label=STR, started_at=TIME,
            is_away=BOOL, is_suspicious=note(BOOL, "Вставка текста не с этого сайта"), duration_text=STR,
            length=INT, from_site=BOOL, text=STR)


SCHEMAS = {
    "Event": EVENT,
    "EventRow": extend(EVENT, student=STR, school_class=STR, place=STR, is_theory=BOOL),
    "EventSummary": obj(copies=INT, pastes=INT, outside=note(INT, "Вставки не с этого сайта"), aways=INT,
                        away_time=null(NUM)),
}


PATHS = {
    "event/": {"post": op(LOG, "Записать действие ученика", STUDENT, ref("Ok"), obj(
        ("uuid", "task", "ago", "duration", "text", "length", "fromSite"),
        kind=note(enum("copy", "cut", "paste", "tab", "window", "close", "opened"),
                  "opened: ученик снова открыл задачу, uuid не нужен"),
        uuid={"type": "string", "format": "uuid"}, topic=INT, task=null(INT),
        ago=note(NUM, "Сколько секунд назад"), duration=note(NUM, "Секунды"), text=STR, length=INT,
        fromSite=BOOL), errors=[400])},
    "teacher/activity/": {"get": op(LOG, "Журнал действий учеников", TEACHER, obj(
        page=page(ref("EventRow")), summary=ref("EventSummary"), classes=arr(ref("Option")),
        students=arr(ref("Option"))),
        query=[CLASS_ID, ("student", INT), ("kind", enum("paste", "copy", "away")), PAGE])},
}
