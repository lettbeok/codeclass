"""Действия ученика: черновик, проверка, сдача и журнал."""
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from ...auth import get_student, login_again, student_required
from ...models import Task
from ...selectors import courses
from ...services import activity, works
from ...services.checking import compare
from ...services.errors import AlreadySubmitted, ServiceError
from ..common import fail, ok, read_json
from .access import find_task


@require_POST
@student_required
def draft(request, pk):
    task, student = find_task(request, pk)
    return JsonResponse({"saved": works.save_draft(student, task, read_json(request).get("code"))})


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
        work, results = works.submit(student, task, data.get("code"), data.get("outputs"))
    except AlreadySubmitted as e:
        return fail(str(e), 409)
    return JsonResponse({"results": results, "passed": work.passed, "total": work.total,
                         "score": work.auto_score if task.is_graded else None})


@require_POST
@student_required
def event(request):
    data, student = read_json(request), get_student(request)

    def pk(name):
        return data[name] if isinstance(data.get(name), int) else None

    topic = courses.visible_topics(student).filter(pk=pk("topic")).first()
    task = Task.objects.filter(pk=pk("task"), topic=topic).first() if topic else None
    if data.get("kind") == "opened":
        activity.close_page_leaves(student, task)
        return ok()
    try:
        activity.record(student, topic, task, data)
    except ServiceError as e:
        return fail(str(e))
    return ok()
