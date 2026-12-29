from django.conf import settings
from django.urls import include, path, re_path

from core.views import spa

urlpatterns = [
    *[path("api/", include(f"{app}.urls")) for app in settings.LOCAL_APPS],
    re_path(r"^(?!api/|static/)", spa.index),     # все страницы рисует фронтенд
]
handler403 = "core.views.errors.forbidden"
handler404 = "core.views.errors.not_found"
handler500 = "core.views.errors.server_error"
