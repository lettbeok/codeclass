"""Чтение тем и задач. Здесь решается, что именно видит ученик."""
from django.db.models import Count, Prefetch, Q

from ..models import Task, Topic, Work


def active_topics():
    """Темы не из архива."""
    return Topic.objects.filter(archived_at=None)


def active_tasks():
    """Задачи, которых нет в архиве ни самих по себе, ни вместе с темой."""
    return Task.objects.filter(archived_at=None, topic__archived_at=None)


def topics_with_tasks():
    return active_topics().prefetch_related(Prefetch("tasks", active_tasks()), "classes")


def archive():
    """(темы, задачи). Задачи архивной темы отдельно не показываются: они вернутся вместе с ней."""
    topics = Topic.objects.exclude(archived_at=None).annotate(n=Count("tasks", filter=Q(tasks__archived_at=None)))
    return topics.order_by("-archived_at"), archived_tasks().select_related("topic").order_by("-archived_at")


def archived_tasks():
    return Task.objects.filter(topic__archived_at=None).exclude(archived_at=None)


def visible_topics(student):
    return Topic.visible_to(student)


def visible_tasks(student):
    return active_tasks().filter(is_published=True, topic__in=visible_topics(student))


def attach_works(tasks, student):
    """Добавляет каждой задаче поле work: работа этого ученика или None."""
    works = {w.task_id: w for w in Work.objects.filter(student=student, task__in=tasks)} if student else {}
    for task in tasks:
        task.work = works.get(task.id)
    return tasks


def topics_with_progress(student):
    topics = list(visible_topics(student).prefetch_related(Prefetch("tasks", active_tasks())))
    for topic in topics:
        topic.task_list = attach_works([t for t in topic.tasks.all() if t.is_published], student)
        topic.done = sum(bool(t.work and t.work.submitted_at) for t in topic.task_list)
    return topics


def next_order(queryset):
    last = queryset.order_by("-order").first()
    return last.order + 1 if last else 1
