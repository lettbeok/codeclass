"""Первый запуск, темы и задачи, архив. DELETE убирает в архив, оттуда запись можно вернуть."""
from django.contrib import auth
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from core.http import fail, invalid, ok, read_json
from core.serializers import moment, option
from people.auth import get_teacher, teacher_required
from people.forms import TeacherForm
from people.models import SchoolClass
from people.selectors import archived_classes, archived_students
from people.serializers import class_option
from people.services import is_configured

from . import selectors, serializers
from .forms import TaskForm, TopicForm, build_test_formset, form_classes
from .models import Task, Topic
from .services import first_run


@require_POST
def setup(request):
    """Создание первого учителя. Доступно только на компьютере, где запущен сайт."""
    if is_configured():
        return fail("Учётная запись учителя уже создана.", 409)
    if request.META.get("REMOTE_ADDR") not in ("127.0.0.1", "::1"):
        return fail("Первую учётную запись можно создать только на компьютере, где запущен сайт.", 403)
    form = TeacherForm(read_json(request))
    if not form.is_valid():
        return invalid(form)
    auth.login(request, first_run(form))
    return ok()


@require_GET
@teacher_required
def topics(request):
    return JsonResponse({"topics": [
        {"id": t.id, "title": t.title, "order": t.order, "is_published": t.is_published,
         "classes": [class_option(c)["name"] for c in t.classes.all()], "tasks": [serializers.task_row(x) for x in t.tasks.all()]}
        for t in selectors.topics_with_tasks()]})


@require_http_methods(["GET", "POST"])
@teacher_required
def topic_new(request):
    if request.method == "POST":
        return _save_topic(request, None)
    return _topic_page({"id": None, "title": "", "order": selectors.next_order(Topic.active()), "content": "",
                        "classes": [], "is_published": True}, [], SchoolClass.active())


@require_http_methods(["GET", "PUT", "DELETE"])
@teacher_required
def topic(request, pk):
    obj = get_object_or_404(Topic.active(), pk=pk)
    if request.method == "DELETE":
        obj.archive()
        return ok()
    if request.method == "PUT":
        return _save_topic(request, obj)
    return _topic_page(serializers.topic_form(obj), obj.tasks.filter(archived_at=None), form_classes(obj))


def _topic_page(form, tasks, classes):
    return JsonResponse({"topic": form, "tasks": [serializers.task_row(t) for t in tasks],
                         "classes": [class_option(c) for c in classes]})


def _save_topic(request, obj):
    form = TopicForm(read_json(request), instance=obj)
    return ok(id=form.save().pk) if form.is_valid() else invalid(form)


@require_http_methods(["GET", "POST"])
@teacher_required
def task_new(request, topic_id):
    topic = get_object_or_404(Topic.active(), pk=topic_id)
    if request.method == "POST":
        return _save_task(request, topic, None)
    empty = Task(topic=topic, order=selectors.next_order(topic.tasks.filter(archived_at=None)))
    return _task_page(topic, {
        "id": None, "title": "", "kind": empty.kind, "order": empty.order, "statement": "", "starter_code": "",
        "criteria": "", "max_score": empty.max_score, "is_published": True, "tests": []})


@require_http_methods(["GET", "PUT", "DELETE"])
@teacher_required
def task(request, pk):
    obj = get_object_or_404(Task.active().select_related("topic"), pk=pk)
    if request.method == "DELETE":
        obj.archive()
        return ok()
    if request.method == "PUT":
        return _save_task(request, obj.topic, obj)
    return _task_page(obj.topic, serializers.task_form(obj))


def _task_page(topic, form):
    return JsonResponse({"topic": option(topic), "task": form,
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


@require_GET
@teacher_required
def archive(request):
    """Весь архив на одной странице, вместе с классами и учениками."""
    def row(obj, **fields):
        return {**option(obj), "archived_at": moment(obj.archived_at), **fields}

    teacher = get_teacher(request)
    return JsonResponse({
        "classes": [row(c, students=c.n) for c in archived_classes(teacher)],
        "students": [row(s, school_class=str(s.school_class)) for s in archived_students(teacher)],
        "topics": [row(t, tasks=t.n) for t in selectors.archived_topics()],
        "tasks": [row(t, topic=t.topic.title) for t in selectors.archived_tasks()]})
