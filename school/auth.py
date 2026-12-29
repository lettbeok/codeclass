from functools import wraps

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect

from .models import Student


def get_student(request):
    if not hasattr(request, "_student"):
        pk = request.session.get("student_id")
        request._student = Student.objects.select_related("school_class").filter(pk=pk).first() if pk else None
    return request._student


def current_student(request):
    return {"student": get_student(request) if hasattr(request, "session") else None}


def student_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if get_student(request) is None:
            if request.path.startswith("/api/"):
                return JsonResponse({"error": "Войдите на сайт заново."}, status=401)
            return redirect("login")
        return view(request, *args, **kwargs)
    return wrapper


teacher_required = login_required
