"""Чтение тем и задач. Здесь решается, что именно видит ученик."""
from django.db.models import Prefetch

from ..models import Task, Topic, Work


def topics_with_tasks():
    return Topic.active().prefetch_related(Prefetch("tasks", Task.active()), "classes")


def visible_topics(student):
    return Topic.visible_to(student)


def visible_tasks(student):
    return Task.active().filter(is_published=True, topic__in=visible_topics(student))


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


def next_order(queryset):
    last = queryset.order_by("-order").first()
    return last.order + 1 if last else 1
