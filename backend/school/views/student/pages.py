"""Данные для страниц ученика. Тему и задачу может открыть и учитель, в режиме просмотра."""
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from ... import serializers
from ...auth import get_student, login_again, student_required
from ...selectors import courses
from ...selectors import works as work_selectors
from ...services import works as work_service
from ..common import render_markdown
from .access import find_task, find_topic


@require_GET
@student_required
def home(request):
    return JsonResponse({"topics": [
        {"id": t.id, "title": t.title, "done": t.done, "tasks": [serializers.task_row(x) for x in t.task_list]}
        for t in courses.topics_with_progress(get_student(request))]})


@require_GET
def topic(request, pk):
    obj, student = find_topic(request, pk)
    if obj is None:
        return login_again()
    tasks = obj.tasks.filter(archived_at=None)
    if student:
        tasks = tasks.filter(is_published=True)
    return JsonResponse({
        "id": obj.id, "title": obj.title, "content": render_markdown(obj.content), "preview": student is None,
        "tasks": [serializers.task_row(t) for t in courses.attach_works(list(tasks), student)]})


@require_GET
def task(request, pk):
    obj, student = find_task(request, pk)
    if obj is None:
        return login_again()
    work = work_service.open_work(student, obj) if student else None
    tests = list(obj.tests.all())
    return JsonResponse({
        "id": obj.id, "title": obj.title, "is_graded": obj.is_graded, "topic": serializers.option(obj.topic),
        "statement": render_markdown(obj.statement), "criteria": obj.criteria if obj.is_graded else "",
        "preview": student is None, "locked": bool(work and obj.is_graded and work.submitted_at),
        "work": serializers.work_state(work),
        "code": work.code if work else obj.starter_code, "starter": obj.starter_code,
        "examples": [{"stdin": t.stdin, "expected": t.expected} for t in tests if not t.is_hidden],
        "tests": [{"id": t.id, "stdin": t.stdin, "hidden": t.is_hidden} for t in tests]})


@require_GET
@student_required
def scores(request):
    student = get_student(request)
    opened = set(courses.visible_tasks(student).values_list("pk", flat=True))
    return JsonResponse({"works": [
        {**serializers.work_state(w), "id": w.id, "can_open": w.task_id in opened, "task": serializers.option(w.task), "topic": w.task.topic.title}
        for w in work_selectors.scores_of(student)]})
