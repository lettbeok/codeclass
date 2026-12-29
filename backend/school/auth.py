"""Кто вошёл на сайт. Без входа API отвечает 401, а на страницу входа переводит фронтенд."""
from functools import wraps

from django.http import JsonResponse

from .models import Student, Teacher

LOGIN_AGAIN = "Войдите на сайт заново."


def get_student(request):
    if not hasattr(request, "_student"):
        pk = request.session.get("student_id")
        request._student = Student.active().select_related("school_class").filter(pk=pk).first() if pk else None
    return request._student


def get_teacher(request):
    """Учитель или None. Пользователь Django без записи Teacher учителем не считается."""
    if not hasattr(request, "_teacher"):
        user = request.user
        request._teacher = Teacher.objects.filter(pk=user.pk).first() if user.is_authenticated else None
    return request._teacher


def login_again():
    return JsonResponse({"error": LOGIN_AGAIN}, status=401)


def student_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        return view(request, *args, **kwargs) if get_student(request) else login_again()
    return wrapper


def teacher_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        return view(request, *args, **kwargs) if get_teacher(request) else login_again()
    return wrapper
