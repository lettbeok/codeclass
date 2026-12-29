"""Проверка работ."""
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from ... import serializers
from ...auth import get_teacher, teacher_required
from ...forms import ReviewForm
from ...models import SchoolClass, Work
from ...selectors import activity
from ...selectors import works as selectors
from ...selectors.access import available
from ...services import works as service
from ...services.errors import NotReviewable
from ..common import fail, invalid, ok, read_json, render_markdown, to_int


@require_GET
@teacher_required
def works(request):
    teacher = get_teacher(request)
    items = selectors.for_review(teacher, to_int(request.GET.get("class", "")), request.GET.get("show") == "all")
    return JsonResponse({"page": serializers.page(Paginator(items, 50).get_page(request.GET.get("page")), serializers.work_row),
                         "classes": [serializers.option(c) for c in available(SchoolClass.active(), teacher)]})


def _works(request):
    return available(Work.objects.all(), get_teacher(request))


@require_http_methods(["GET", "PUT"])
@teacher_required
def work(request, pk):
    obj = get_object_or_404(_works(request).select_related("student__school_class", "task__topic"), pk=pk)
    if request.method == "PUT":
        form = ReviewForm(read_json(request), instance=obj)
        if not form.is_valid():
            return invalid(form)
        try:
            service.review(obj, get_teacher(request), form.cleaned_data["teacher_score"], form.cleaned_data["comment"])
        except NotReviewable as e:
            return fail(str(e), 409)
        return ok()
    events = activity.events(student_id=obj.student_id).filter(task=obj.task)
    return JsonResponse({
        **serializers.work_row(obj), "topic": obj.task.topic.title, "opened_at": serializers.moment(obj.opened_at),
        "attempts": obj.attempts, "statement": render_markdown(obj.task.statement), "criteria": obj.task.criteria,
        "auto_score": obj.auto_score, "comment": obj.comment, "code": obj.code,
        "tests": [{"id": t.id, "stdin": t.stdin} for t in obj.task.tests.all()],
        "events": [serializers.event(e) for e in events.order_by("started_at")[:300]],
        "summary": activity.summary(events),
        "history": [serializers.attempt(a) for a in obj.history.all()[:30]]})


@require_POST
@teacher_required
def work_return(request, pk):
    service.return_to_student(get_object_or_404(_works(request), pk=pk))
    return ok()


@require_POST
@teacher_required
def work_recheck(request, pk):
    obj = get_object_or_404(_works(request), pk=pk, submitted_at__isnull=False)
    results, changed = service.recheck(obj, read_json(request).get("outputs"))
    return JsonResponse({"results": results, "passed": obj.passed, "total": obj.total, "score": obj.auto_score,
                         "changed": changed})
