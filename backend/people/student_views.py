"""Кто на сайте, вход и выход ученика."""
from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from core.errors import ServiceError
from core.http import fail, ok, read_json, to_int
from core.serializers import option

from . import serializers
from .auth import get_student, get_teacher
from .models import SchoolClass, Student
from .services import check_pin, is_configured


@require_GET
@ensure_csrf_cookie
def session(request):
    """С этого запроса фронтенд начинает работу."""
    student, teacher = get_student(request), get_teacher(request)
    return JsonResponse({
        "student": serializers.student(student) if student else None,
        "teacher": serializers.teacher(teacher) if teacher else None,
        "configured": is_configured()})


@require_GET
def classes(request):
    """Открыто без входа, как и список учеников: по ним ученик выбирает себя."""
    return JsonResponse({"classes": [option(c) for c in SchoolClass.active()]})


@require_GET
def students_of_class(request, class_id):
    students = Student.active().filter(school_class_id=class_id)
    return JsonResponse({"students": [option(s) for s in students]})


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
