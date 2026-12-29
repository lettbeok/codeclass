"""Адреса API. Запросы к ним собраны во фронтенде в src/api/: при изменении правьте обе стороны
и описание для Swagger в school/openapi.py."""
from django.urls import include, path

from ..views import docs

urlpatterns = [
    path("", include("school.urls.student")),
    path("teacher/", include("school.urls.teacher")),
    path("docs/", docs.swagger),
    path("openapi.json", docs.schema),
]
