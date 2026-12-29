"""Вход и выход ученика."""
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from ... import serializers
from ...models import SchoolClass, Student
from ...services.errors import ServiceError
from ...services.student_login import check_pin
from ..common import fail, ok, read_json, to_int


@require_GET
def classes(request):
    """Открыто без входа, как и список учеников: по ним ученик выбирает себя."""
    return JsonResponse({"classes": [serializers.option(c) for c in SchoolClass.objects.all()]})


@require_GET
def students_of_class(request, class_id):
    students = Student.objects.filter(school_class_id=class_id)
    return JsonResponse({"students": [serializers.option(s) for s in students]})


@require_POST
def login(request):
    data = read_json(request)
    try:
        student = check_pin(to_int(data.get("student")), data.get("pin"))
    except ServiceError as e:
        return fail(str(e))
    request.session.flush()
    request.session["student_id"] = student.pk
    return ok()


@require_POST
def logout(request):
    request.session.flush()
    return ok()
