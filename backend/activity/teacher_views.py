"""Журнал действий."""
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from core.http import to_int
from core.serializers import option
from core.serializers import page as page_of
from people.access import available
from people.auth import get_teacher, teacher_required
from people.models import SchoolClass, Student

from . import selectors, serializers


@require_GET
@teacher_required
def activity(request):
    teacher = get_teacher(request)
    class_id, student_id = to_int(request.GET.get("class", "")), to_int(request.GET.get("student", ""))
    events = available(selectors.events(class_id, student_id, request.GET.get("kind", "")), teacher)
    page = Paginator(events.select_related("student__school_class", "task", "topic"), 100).get_page(request.GET.get("page"))
    return JsonResponse({
        "page": page_of(page, serializers.event_row), "summary": selectors.summary(events),
        "classes": [option(c) for c in available(SchoolClass.active(), teacher)],
        "students": [option(s) for s in available(Student.active(), teacher).filter(
            school_class_id=class_id)] if class_id else []})
