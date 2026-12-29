from django.urls import include, path, re_path

from school.views import spa

urlpatterns = [
    path("api/", include("school.urls")),
    re_path(r"^(?!api/|static/)", spa.index),     # все страницы рисует фронтенд
]
handler403 = "school.views.errors.forbidden"
handler404 = "school.views.errors.not_found"
handler500 = "school.views.errors.server_error"
