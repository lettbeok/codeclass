"""Адреса API. Запросы к ним собраны во фронтенде в src/api/: при изменении правьте обе стороны."""
from django.urls import include, path

urlpatterns = [
    path("", include("school.urls.student")),
    path("teacher/", include("school.urls.teacher")),
]
