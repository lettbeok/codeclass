from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path

from core.views import spa

urlpatterns = [
    *[path("api/", include(f"{app}.urls")) for app in settings.LOCAL_APPS],
    path("admin/", admin.site.urls),
    re_path(r"^(?!api/|static/|admin(?:/|$))", spa.index),     # остальные страницы рисует фронтенд
]
handler403 = "core.views.errors.forbidden"
handler404 = "core.views.errors.not_found"
handler500 = "core.views.errors.server_error"
