"""Объекты -> словари для JSON. Здесь решается, какие поля вообще уходят в браузер."""
from django.utils import timezone


def moment(value):
    """Время в часовом поясе школы. Фронтенд показывает его как есть, без пересчёта."""
    return timezone.localtime(value).isoformat(timespec="seconds") if value else None


def option(obj):
    """Пункт выпадающего списка: класс, ученик, тема."""
    return {"id": obj.id, "name": str(obj)}


def class_option(obj):
    """Класс у темы. Архивный подписан: иначе непонятно, почему тему никто не видит."""
    return {"id": obj.id, "name": f"{obj} (в архиве)" if obj.is_archived else str(obj)}


def student(obj):
    return {"id": obj.id, "name": str(obj), "school_class": str(obj.school_class)}


def teacher(obj):
    return {"name": str(obj), "username": obj.username}


def page(page_obj, serialize):
    return {"items": [serialize(x) for x in page_obj], "number": page_obj.number, "pages": page_obj.paginator.num_pages}


# ---------- работы ----------

def work_state(work):
    """Состояние работы для ученика."""
    if work is None:
        return None
    return {"submitted_at": moment(work.submitted_at), "checked": bool(work.checked_at), "score": work.score,
            "max_score": work.max_score, "passed": work.passed, "total": work.total, "is_solved": work.is_solved,
            "comment": work.comment if work.checked_at else ""}


def work_row(work):
    """Строка в списках учителя."""
    return {"id": work.id, "student": str(work.student), "school_class": str(work.student.school_class),
            "student_archived": work.student.is_archived,
            "task": work.task.title, "is_graded": work.task.is_graded, "submitted_at": moment(work.submitted_at),
            "passed": work.passed, "total": work.total, "score": work.score, "max_score": work.max_score,
            "checked": bool(work.checked_at)}


def attempt(obj):
    """Одна сдача в истории работы, только для учителя."""
    return {"number": obj.number, "submitted_at": moment(obj.submitted_at), "passed": obj.passed, "total": obj.total,
            "score": obj.score, "max_score": obj.max_score, "checked": bool(obj.checked_at), "comment": obj.comment,
            "code": obj.code}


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
            "starter_code": task.starter_code, "criteria": task.criteria, "max_score": task.max_score, "is_published": task.is_published,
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
