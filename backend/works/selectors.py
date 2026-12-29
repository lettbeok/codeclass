"""Чтение работ и баллов: прогресс ученика, проверка, журнал класса."""
from django.db.models import Prefetch, Q

from courses.models import Task
from courses.selectors import visible_topics
from people.access import available
from people.models import Student

from .models import Work


def attach_works(tasks, student):
    """Добавляет каждой задаче поле work: работа этого ученика или None."""
    works = {w.task_id: w for w in Work.objects.filter(student=student, task__in=tasks)} if student else {}
    for task in tasks:
        task.work = works.get(task.id)
    return tasks


def topics_with_progress(student):
    topics = list(visible_topics(student).prefetch_related(Prefetch("tasks", Task.active())))
    for topic in topics:
        topic.task_list = attach_works([t for t in topic.tasks.all() if t.is_published], student)
        topic.done = sum(bool(t.work and t.work.submitted_at) for t in topic.task_list)
    return topics


def submitted():
    return Work.objects.filter(submitted_at__isnull=False)


def pending():
    """Сданные работы на оценивание, которые учитель ещё не проверил."""
    return submitted().filter(task__kind=Task.GRADED, checked_at=None)


def scores_of(student):
    return submitted().filter(student=student, task__kind=Task.GRADED).select_related(
        "task__topic").order_by("-submitted_at")


def for_review(teacher, class_id=None, show_all=False):
    """Работы учеников из архива видны только среди всех работ."""
    works = available(submitted() if show_all else pending().filter(student__in=Student.active()), teacher)
    if class_id:
        works = works.filter(student__school_class_id=class_id)
    return works.select_related("student__school_class", "task__topic").order_by("-submitted_at")


def gradebook(school_class):
    """Журнал класса: ученики (в поле cells лежат их работы) и задачи-столбцы."""
    students = list(school_class.students.filter(archived_at=None))
    # Задача из архива остаётся в журнале, если кто-то в классе её сдал.
    tasks = list(Task.objects.filter(kind=Task.GRADED).filter(
        Q(topic__classes=None) | Q(topic__classes=school_class)
    ).filter(
        Q(archived_at=None, topic__archived_at=None) | Q(works__in=submitted().filter(student__in=students))
    ).select_related("topic").distinct().order_by("topic__order", "topic_id", "order", "id"))
    works = {(w.student_id, w.task_id): w for w in submitted().filter(student__in=students, task__in=tasks)}
    for student in students:
        student.cells = [works.get((student.id, task.id)) for task in tasks]
    return students, tasks
