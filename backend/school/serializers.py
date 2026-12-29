"""Объекты -> словари для JSON. Здесь решается, какие поля вообще уходят в браузер."""
from django.utils import timezone


def moment(value):
    """Время в часовом поясе школы. Фронтенд показывает его как есть, без пересчёта."""
    return timezone.localtime(value).isoformat(timespec="seconds") if value else None


def option(obj):
    """Пункт выпадающего списка: класс, ученик, тема."""
    return {"id": obj.id, "name": str(obj)}


def student(obj):
    return {"id": obj.id, "name": str(obj), "school_class": str(obj.school_class)}


def teacher(user):
    return {"name": user.get_full_name() or user.username, "username": user.username}


def page(page_obj, serialize):
    return {"items": [serialize(x) for x in page_obj], "number": page_obj.number, "pages": page_obj.paginator.num_pages}


# ---------- работы ----------

def work_state(work):
    """Состояние работы для ученика."""
    if work is None:
        return None
    return {"submitted_at": moment(work.submitted_at), "checked": bool(work.checked_at), "score": work.score,
            "passed": work.passed, "total": work.total, "is_solved": work.is_solved,
            "comment": work.comment if work.checked_at else ""}


def work_row(work):
    """Строка в списках учителя."""
    return {"id": work.id, "student": str(work.student), "school_class": str(work.student.school_class),
            "task": work.task.title, "is_graded": work.task.is_graded, "submitted_at": moment(work.submitted_at),
            "passed": work.passed, "total": work.total, "score": work.score, "checked": bool(work.checked_at)}


# ---------- темы и задачи ----------

def task_row(task):
    """Задача в списке. Поле work есть, если до этого вызван selectors.courses.attach_works."""
    return {"id": task.id, "title": task.title, "is_graded": task.is_graded, "is_published": task.is_published,
            "work": work_state(getattr(task, "work", None))}


def topic_form(topic):
    return {"id": topic.id, "title": topic.title, "order": topic.order, "content": topic.content,
            "classes": [c.id for c in topic.classes.all()], "is_published": topic.is_published}


def task_form(task):
    return {"id": task.id, "title": task.title, "kind": task.kind, "order": task.order, "statement": task.statement,
            "starter_code": task.starter_code, "criteria": task.criteria, "is_published": task.is_published,
            "tests": [{"id": t.id, "stdin": t.stdin, "expected": t.expected, "is_hidden": t.is_hidden}
                      for t in task.tests.all()]}


# ---------- журнал действий ----------

def event(obj):
    return {"id": obj.id, "kind": obj.kind, "kind_label": obj.get_kind_display(), "started_at": moment(obj.started_at),
            "is_away": obj.is_away, "is_suspicious": obj.is_suspicious, "duration_text": obj.duration_text,
            "length": obj.length, "from_site": obj.from_site, "text": obj.text}


def event_row(obj):
    return {**event(obj), "student": str(obj.student), "school_class": str(obj.student.school_class),
            "place": str(obj.task or obj.topic or ""), "is_theory": obj.task_id is None}
