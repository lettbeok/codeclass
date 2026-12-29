"""Архив классов, учеников, тем и задач."""
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET, require_POST

from ... import serializers
from ...auth import get_teacher, teacher_required
from ...selectors import archive as selectors
from ...selectors.access import available
from ...services import archive as service
from ...services.errors import ServiceError
from ..common import fail, ok


@require_GET
@teacher_required
def archive(request):
    def row(obj, **fields):
        return {**serializers.option(obj), "archived_at": serializers.moment(obj.archived_at), **fields}

    teacher = get_teacher(request)
    return JsonResponse({
        "classes": [row(c, students=c.n) for c in selectors.classes(teacher)],
        "students": [row(s, school_class=str(s.school_class)) for s in selectors.students(teacher)],
        "topics": [row(t, tasks=t.n) for t in selectors.topics()],
        "tasks": [row(t, topic=t.topic.title) for t in selectors.tasks()]})


@require_POST
@teacher_required
def restore(request, pk, model):
    """model задан в urls/teacher.py."""
    try:
        service.restore(get_object_or_404(available(model.archived(), get_teacher(request)), pk=pk))
    except ServiceError as e:
        return fail(str(e), 409)
    return ok()
