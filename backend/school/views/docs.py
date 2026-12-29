"""Swagger: описание API для разработчиков. Работает только при CODECLASS_DEBUG=1, на уроке отвечает 404."""
from functools import wraps

from django.conf import settings
from django.http import Http404, HttpResponse, JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET

from .. import openapi

PAGE = """<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>CodeClass API</title>
  <link rel="stylesheet" href="/static/vendor/swagger-ui/swagger-ui.css">
</head>
<body>
  <div id="swagger"></div>
  <script src="/static/vendor/swagger-ui/swagger-ui-bundle.js"></script>
  <script>
    SwaggerUIBundle({
      url: "/api/openapi.json", dom_id: "#swagger", deepLinking: true,
      requestInterceptor(request) {
        const token = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
        if (token) request.headers["X-CSRFToken"] = token[1];
        return request;
      },
    });
  </script>
</body>
</html>
"""


def debug_only(view):
    @wraps(view)
    def wrapper(request):
        if not settings.DEBUG:
            raise Http404
        return view(request)
    return wrapper


@require_GET
@debug_only
@ensure_csrf_cookie
def swagger(request):
    return HttpResponse(PAGE)


@require_GET
@debug_only
def schema(request):
    return JsonResponse(openapi.build(), json_dumps_params={"ensure_ascii": False})
