"""Чтение тем и задач. Здесь решается, что именно видит ученик."""
from django.db.models import Prefetch

from core.models import count_active

from .models import Task, Topic


def topics_with_tasks():
    return Topic.active().prefetch_related(Prefetch("tasks", Task.active()), "classes")


def visible_topics(student):
    return Topic.visible_to(student)


def visible_tasks(student):
    return Task.active().filter(is_published=True, topic__in=visible_topics(student))


def next_order(queryset):
    last = queryset.order_by("-order").first()
    return last.order + 1 if last else 1


def archived_topics():
    return Topic.archived().annotate(n=count_active("tasks")).order_by("-archived_at")


def archived_tasks():
    return Task.archived().select_related("topic").order_by("-archived_at")
