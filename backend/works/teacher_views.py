"""Журнал класса и проверка работ."""
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from activity.selectors import events as events_of
from activity.selectors import summary
from activity.serializers import event
from core.http import fail, invalid, ok, read_json, render_markdown, to_int
from core.serializers import moment, option
from core.serializers import page as page_of
from people.access import available, find_class
from people.auth import get_teacher, teacher_required
from people.models import SchoolClass
from people.selectors import colleagues

from . import selectors, serializers, services
from .forms import ReviewForm
from .models import Work


@require_http_methods(["GET", "DELETE"])
@teacher_required
def school_class(request, pk):
    """Страница класса: ученики, их баллы и учителя. Остальные действия с классом в people."""
    obj = find_class(request, pk)
    if request.method == "DELETE":
        obj.archive()
        return ok()
    students, tasks = selectors.gradebook(obj)

    def cell(work):
        return work and {"id": work.id, "score": work.score, "max_score": work.max_score, "checked": bool(work.checked_at)}

    me = get_teacher(request)
    return JsonResponse({**option(obj), "teachers": [
        {**option(t), "is_me": t == me} for t in obj.teachers.order_by("last_name", "first_name", "username")],
        "colleagues": [option(t) for t in colleagues(obj)], "tasks": [
        {**option(t), "max_score": t.max_score, "is_archived": t.is_archived}
        for t in tasks], "students": [
        {**option(s), "last_name": s.last_name, "first_name": s.first_name, "pin": s.pin, "is_locked": s.is_locked, "works": [cell(w) for w in s.cells]}
        for s in students]})


@require_GET
@teacher_required
def works(request):
    teacher = get_teacher(request)
    items = selectors.for_review(teacher, to_int(request.GET.get("class", "")), request.GET.get("show") == "all")
    return JsonResponse({"page": page_of(Paginator(items, 50).get_page(request.GET.get("page")), serializers.work_row),
                         "classes": [option(c) for c in available(SchoolClass.active(), teacher)]})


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
            services.review(obj, get_teacher(request), form.cleaned_data["teacher_score"], form.cleaned_data["comment"])
        except services.NotReviewable as e:
            return fail(str(e), 409)
        return ok()
    events = events_of(student_id=obj.student_id).filter(task=obj.task)
    return JsonResponse({
        **serializers.work_row(obj), "topic": obj.task.topic.title, "opened_at": moment(obj.opened_at),
        "attempts": obj.attempts, "statement": render_markdown(obj.task.statement), "criteria": obj.task.criteria,
        "auto_score": obj.auto_score, "comment": obj.comment, "code": obj.code,
        "tests": [{"id": t.id, "stdin": t.stdin} for t in obj.task.tests.all()],
        "events": [event(e) for e in events.order_by("started_at")[:300]],
        "summary": summary(events),
        "history": [serializers.attempt(a) for a in obj.history.all()[:30]]})


@require_POST
@teacher_required
def work_return(request, pk):
    services.return_to_student(get_object_or_404(_works(request), pk=pk))
    return ok()


@require_POST
@teacher_required
def work_recheck(request, pk):
    obj = get_object_or_404(_works(request), pk=pk, submitted_at__isnull=False)
    results, changed = services.recheck(obj, read_json(request).get("outputs"))
    return JsonResponse({"results": results, "passed": obj.passed, "total": obj.total, "score": obj.auto_score,
                         "changed": changed})
