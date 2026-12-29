"""Кто сейчас на сайте. С этого запроса фронтенд начинает работу."""
from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET

from .. import serializers
from ..auth import get_student
from ..services.teachers import is_configured


@require_GET
@ensure_csrf_cookie
def session(request):
    student = get_student(request)
    return JsonResponse({
        "student": serializers.student(student) if student else None,
        "teacher": serializers.teacher(request.user) if request.user.is_authenticated else None,
        "configured": is_configured()})
