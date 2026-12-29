"""Классы и ученики. DELETE убирает в архив, вернуть запись можно в archive.py."""
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_http_methods, require_POST

from ... import serializers
from ...auth import get_teacher, teacher_required
from ...forms import ClassForm, NewStudentForm, StudentForm
from ...models import SchoolClass, Student, Teacher
from ...selectors import works
from ...selectors.access import available, colleagues
from ...services import class_teachers
from ...services.errors import ServiceError
from ..common import fail, invalid, ok, read_json, to_int


def _class(request, pk):
    return get_object_or_404(available(SchoolClass.active(), get_teacher(request)), pk=pk)


@require_http_methods(["GET", "POST"])
@teacher_required
def classes(request):
    """Свои классы и создание нового."""
    if request.method == "POST":
        form = ClassForm(read_json(request))
        return ok(id=class_teachers.create_class(form, get_teacher(request)).pk) if form.is_valid() else invalid(form)
    return JsonResponse({"grades": list(SchoolClass.GRADES), "letters": list(SchoolClass.LETTERS), "classes": [
        {**serializers.option(c), "students": c.n} for c in available(SchoolClass.active(), get_teacher(request)).annotate(
            n=Count("students", filter=Q(students__archived_at=None))
        ).order_by(*SchoolClass._meta.ordering)]})      # с Count порядок из Meta не действует


@require_http_methods(["GET", "DELETE"])
@teacher_required
def school_class(request, pk):
    obj = _class(request, pk)
    if request.method == "DELETE":
        obj.archive()
        return ok()
    students, tasks = works.gradebook(obj)

    def cell(work):
        return work and {"id": work.id, "score": work.score, "max_score": work.max_score, "checked": bool(work.checked_at)}

    me = get_teacher(request)
    return JsonResponse({**serializers.option(obj), "teachers": [
        {**serializers.option(t), "is_me": t == me} for t in obj.teachers.order_by("last_name", "first_name", "username")],
        "colleagues": [serializers.option(t) for t in colleagues(obj)], "tasks": [
        {**serializers.option(t), "max_score": t.max_score, "is_archived": t.is_archived}
        for t in tasks], "students": [
        {**serializers.option(s), "last_name": s.last_name, "first_name": s.first_name, "pin": s.pin, "is_locked": s.is_locked, "works": [cell(w) for w in s.cells]}
        for s in students]})


@require_POST
@teacher_required
def teacher_add(request, pk):
    """Открыть класс коллеге."""
    obj = _class(request, pk)
    obj.teachers.add(get_object_or_404(Teacher, pk=to_int(read_json(request).get("teacher")), is_active=True))
    return ok()


@require_http_methods(["DELETE"])
@teacher_required
def teacher_remove(request, pk, teacher_id):
    """Убрать учителя из класса, в том числе себя."""
    obj = _class(request, pk)
    try:
        class_teachers.remove_teacher(obj, get_object_or_404(obj.teachers, pk=teacher_id))
    except ServiceError as e:
        return fail(str(e), 409)
    return ok()


@require_POST
@teacher_required
def student_add(request, pk):
    form = NewStudentForm(read_json(request), instance=Student(school_class=_class(request, pk)))
    return ok(id=form.save().pk) if form.is_valid() else invalid(form)


@require_http_methods(["PUT", "DELETE"])
@teacher_required
def student(request, pk):
    obj = get_object_or_404(available(Student.active(), get_teacher(request)), pk=pk)
    if request.method == "DELETE":
        obj.archive()
        return ok()
    form = StudentForm(read_json(request), instance=obj, teacher=get_teacher(request))
    if not form.is_valid():
        return invalid(form)
    obj = form.save(commit=False)
    obj.failed_logins, obj.locked_until = 0, None
    obj.save()
    return ok(school_class=obj.school_class_id)
