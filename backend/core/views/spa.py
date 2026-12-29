"""Отдаёт собранный фронтенд. Какую страницу показать, решает Vue Router."""
from django.conf import settings
from django.http import HttpResponse
from django.views.decorators.http import require_safe


@require_safe
def index(request):
    try:
        html = (settings.FRONTEND_DIR / "dist" / "index.html").read_text(encoding="utf-8")
    except FileNotFoundError:
        return HttpResponse("Фронтенд не собран. Выполните в папке frontend: npm install, затем npm run build.",
                            content_type="text/plain; charset=utf-8", status=503)
    return HttpResponse(html, headers={"Cache-Control": "no-cache"})
