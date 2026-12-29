"""Классы и ученики. DELETE убирает в архив, вернуть запись можно в archive.py."""
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_http_methods, require_POST

from ... import serializers
from ...auth import teacher_required
from ...forms import ClassForm, StudentForm
from ...models import SchoolClass, Student
from ...selectors import works
from ...services.roster import add_students
from ..common import invalid, ok, read_json


@require_http_methods(["GET", "POST"])
@teacher_required
def classes(request):
    """Список классов и создание нового."""
    if request.method == "POST":
        form = ClassForm(read_json(request))
        return ok(id=form.save().pk) if form.is_valid() else invalid(form)
    return JsonResponse({"classes": [
        {**serializers.option(c), "students": c.n} for c in SchoolClass.active().annotate(
            n=Count("students", filter=Q(students__archived_at=None)))]})


@require_http_methods(["GET", "DELETE"])
@teacher_required
def school_class(request, pk):
    obj = get_object_or_404(SchoolClass.active(), pk=pk)
    if request.method == "DELETE":
        obj.archive()
        return ok()
    students, tasks = works.gradebook(obj)

    def cell(work):
        return work and {"id": work.id, "score": work.score, "max_score": work.max_score, "checked": bool(work.checked_at)}

    return JsonResponse({**serializers.option(obj), "tasks": [
        {**serializers.option(t), "max_score": t.max_score, "is_archived": t.is_archived}
        for t in tasks], "students": [
        {**serializers.option(s), "last_name": s.last_name, "first_name": s.first_name, "pin": s.pin, "is_locked": s.is_locked, "works": [cell(w) for w in s.cells]}
        for s in students]})


@require_POST
@teacher_required
def students_add(request, pk):
    added, errors = add_students(get_object_or_404(SchoolClass.active(), pk=pk), str(read_json(request).get("names", "")))
    return ok(added=added, errors=errors)


@require_http_methods(["PUT", "DELETE"])
@teacher_required
def student(request, pk):
    obj = get_object_or_404(Student.active(), pk=pk)
    if request.method == "DELETE":
        obj.archive()
        return ok()
    form = StudentForm(read_json(request), instance=obj)
    if not form.is_valid():
        return invalid(form)
    obj = form.save(commit=False)
    obj.failed_logins, obj.locked_until = 0, None
    obj.save()
    return ok(school_class=obj.school_class_id)
