"""Кто вошёл на сайт. Без входа API отвечает 401, а на страницу входа переводит фронтенд."""
from functools import wraps

from django.http import JsonResponse

from .models import Student

LOGIN_AGAIN = "Войдите на сайт заново."


def get_student(request):
    if not hasattr(request, "_student"):
        pk = request.session.get("student_id")
        request._student = Student.objects.select_related("school_class").filter(pk=pk).first() if pk else None
    return request._student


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
        return view(request, *args, **kwargs) if request.user.is_authenticated else login_again()
    return wrapper
