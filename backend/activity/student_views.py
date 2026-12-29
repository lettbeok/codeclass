"""Запись действий ученика, их присылает monitor.js."""
from django.views.decorators.http import require_POST

from core.errors import ServiceError
from core.http import fail, ok, read_json
from courses.models import Task
from courses.selectors import visible_topics
from people.auth import get_student, student_required

from . import services


@require_POST
@student_required
def event(request):
    data, student = read_json(request), get_student(request)

    def pk(name):
        return data[name] if isinstance(data.get(name), int) else None

    topic = visible_topics(student).filter(pk=pk("topic")).first()
    task = Task.objects.filter(pk=pk("task"), topic=topic).first() if topic else None
    if data.get("kind") == "opened":
        services.close_page_leaves(student, task)
        return ok()
    try:
        services.record(student, topic, task, data)
    except ServiceError as e:
        return fail(str(e))
    return ok()
