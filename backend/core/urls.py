"""Swagger, только для разработки."""
from django.urls import path

from .views import docs

urlpatterns = [
    path("docs/", docs.swagger),
    path("openapi.json", docs.schema),
]
