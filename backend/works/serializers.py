from core.serializers import moment
from courses.serializers import task_row


def work_state(work):
    """Состояние работы для ученика."""
    if work is None:
        return None
    return {"submitted_at": moment(work.submitted_at), "checked": bool(work.checked_at), "score": work.score,
            "max_score": work.max_score, "passed": work.passed, "total": work.total, "is_solved": work.is_solved,
            "comment": work.comment if work.checked_at else ""}


def task_with_work(task):
    """Задача в списке ученика. До этого вызовите selectors.attach_works."""
    return task_row(task, work_state(task.work))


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
