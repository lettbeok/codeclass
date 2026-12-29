"""Разбор запросов и ответы API."""
import json

import markdown
from django.http import JsonResponse


def render_markdown(text):
    # Теорию и условия пишут только учителя, поэтому HTML в них разрешён.
    return markdown.markdown(text, extensions=["fenced_code", "tables", "sane_lists"])


def read_json(request):
    try:
        data = json.loads(request.body)
    except ValueError:
        data = None
    return data if isinstance(data, dict) else {}


def to_int(value):
    """Целое неотрицательное число из запроса или None."""
    value = str(value)
    return int(value) if value.isdecimal() and len(value) < 19 else None


def ok(**data):
    return JsonResponse({"ok": True, **data})


def fail(text, status=400):
    return JsonResponse({"error": text}, status=status)


def invalid(form, **extra):
    """Ошибки формы: {"errors": {"поле": ["текст"], "__all__": [...]}}."""
    return JsonResponse({"error": "Не сохранено. Исправьте отмеченные поля.", "errors": form.errors, **extra}, status=400)


def is_local(request):
    """Запрос пришёл с компьютера, где запущен сайт."""
    return request.META.get("REMOTE_ADDR") in ("127.0.0.1", "::1")
