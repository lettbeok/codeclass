"""Журнал действий."""
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from ... import serializers
from ...auth import teacher_required
from ...models import SchoolClass, Student
from ...selectors import activity as selectors
from ..common import to_int


@require_GET
@teacher_required
def activity(request):
    class_id, student_id = to_int(request.GET.get("class", "")), to_int(request.GET.get("student", ""))
    events = selectors.events(class_id, student_id, request.GET.get("kind", ""))
    page = Paginator(events.select_related("student__school_class", "task", "topic"), 100).get_page(request.GET.get("page"))
    return JsonResponse({
        "page": serializers.page(page, serializers.event_row), "summary": selectors.summary(events),
        "classes": [serializers.option(c) for c in SchoolClass.objects.all()],
        "students": [serializers.option(s) for s in Student.objects.filter(school_class_id=class_id)] if class_id else []})
