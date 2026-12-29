"""Редактирование тем и задач."""
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET, require_http_methods

from ... import serializers
from ...auth import teacher_required
from ...forms import TaskForm, TopicForm, build_test_formset
from ...models import SchoolClass, Task, Topic
from ...selectors.courses import next_order
from ..common import invalid, ok, read_json


@require_GET
@teacher_required
def topics(request):
    return JsonResponse({"topics": [
        {"id": t.id, "title": t.title, "order": t.order, "is_published": t.is_published,
         "classes": [str(c) for c in t.classes.all()], "tasks": [serializers.task_row(x) for x in t.tasks.all()]}
        for t in Topic.objects.prefetch_related("tasks", "classes")]})


@require_http_methods(["GET", "POST"])
@teacher_required
def topic_new(request):
    if request.method == "POST":
        return _save_topic(request, None)
    return _topic_page({"id": None, "title": "", "order": next_order(Topic.objects.all()), "content": "",
                        "classes": [], "is_published": True}, [])


@require_http_methods(["GET", "PUT", "DELETE"])
@teacher_required
def topic(request, pk):
    obj = get_object_or_404(Topic, pk=pk)
    if request.method == "DELETE":
        obj.delete()
        return ok()
    if request.method == "PUT":
        return _save_topic(request, obj)
    return _topic_page(serializers.topic_form(obj), obj.tasks.all())


def _topic_page(form, tasks):
    return JsonResponse({"topic": form, "tasks": [serializers.task_row(t) for t in tasks],
                         "classes": [serializers.option(c) for c in SchoolClass.objects.all()]})


def _save_topic(request, obj):
    form = TopicForm(read_json(request), instance=obj)
    return ok(id=form.save().pk) if form.is_valid() else invalid(form)


@require_http_methods(["GET", "POST"])
@teacher_required
def task_new(request, topic_id):
    topic = get_object_or_404(Topic, pk=topic_id)
    if request.method == "POST":
        return _save_task(request, topic, None)
    empty = Task(topic=topic, order=next_order(topic.tasks))
    return _task_page(topic, {
        "id": None, "title": "", "kind": empty.kind, "order": empty.order, "statement": "", "starter_code": "",
        "criteria": "", "is_published": True, "tests": []})


@require_http_methods(["GET", "PUT", "DELETE"])
@teacher_required
def task(request, pk):
    obj = get_object_or_404(Task.objects.select_related("topic"), pk=pk)
    if request.method == "DELETE":
        obj.delete()
        return ok()
    if request.method == "PUT":
        return _save_task(request, obj.topic, obj)
    return _task_page(obj.topic, serializers.task_form(obj))


def _task_page(topic, form):
    return JsonResponse({"topic": serializers.option(topic), "task": form,
                         "kinds": [{"id": k, "name": name} for k, name in Task.KINDS]})


def _save_task(request, topic, obj):
    data = read_json(request)
    form = TaskForm(data, instance=obj)
    tests = build_test_formset(data.get("tests"), obj or Task(topic=topic))
    if not (form.is_valid() & tests.is_valid()):      # & вместо and: показать ошибки сразу везде
        return invalid(form, test_errors=tests.errors)
    with transaction.atomic():
        task = form.save(commit=False)
        task.topic = topic
        task.save()
        tests.instance = task
        tests.save()
    return ok(id=task.pk)
