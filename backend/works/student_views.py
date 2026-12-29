"""Темы и задачи для ученика, черновик, проверка и сдача.
Тему и задачу может открыть и учитель, в режиме просмотра."""
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from core.http import fail, read_json, render_markdown
from core.serializers import option
from courses.access import find_task, find_topic
from courses.selectors import visible_tasks
from people.auth import get_student, login_again, student_required

from . import selectors, serializers, services
from .checking import compare


@require_GET
@student_required
def home(request):
    return JsonResponse({"topics": [
        {"id": t.id, "title": t.title, "done": t.done, "tasks": [serializers.task_with_work(x) for x in t.task_list]}
        for t in selectors.topics_with_progress(get_student(request))]})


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
        "tasks": [serializers.task_with_work(t) for t in selectors.attach_works(list(tasks), student)]})


@require_GET
def task(request, pk):
    obj, student = find_task(request, pk)
    if obj is None:
        return login_again()
    work = services.open_work(student, obj) if student else None
    tests = list(obj.tests.all())
    return JsonResponse({
        "id": obj.id, "title": obj.title, "is_graded": obj.is_graded, "topic": option(obj.topic),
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
    opened = set(visible_tasks(student).values_list("pk", flat=True))
    return JsonResponse({"works": [
        {**serializers.work_state(w), "id": w.id, "can_open": w.task_id in opened, "task": option(w.task), "topic": w.task.topic.title}
        for w in selectors.scores_of(student)]})


@require_POST
@student_required
def draft(request, pk):
    task, student = find_task(request, pk)
    return JsonResponse({"saved": services.save_draft(student, task, read_json(request).get("code"))})


@require_POST
def check(request, pk):
    """Проверка без сохранения: примеры для ученика, все тесты для учителя."""
    task, student = find_task(request, pk)
    if task is None:
        return login_again()
    tests = task.tests.filter(is_hidden=False) if student else task.tests.all()
    return JsonResponse({"results": compare(tests, read_json(request).get("outputs"), reveal=student is None)})


@require_POST
@student_required
def submit(request, pk):
    task, student = find_task(request, pk)
    data = read_json(request)
    try:
        work, results = services.submit(student, task, data.get("code"), data.get("outputs"))
    except services.AlreadySubmitted as e:
        return fail(str(e), 409)
    return JsonResponse({"results": results, "passed": work.passed, "total": work.total,
                         "score": work.auto_score if task.is_graded else None})
