from django.urls import path

from ..views.session import session
from ..views.student import api, pages
from ..views.student import session as student_session

urlpatterns = [
    path("session/", session),
    # вход
    path("classes/", student_session.classes),
    path("students/<int:class_id>/", student_session.students_of_class),
    path("login/", student_session.login),
    path("logout/", student_session.logout),
    # страницы
    path("topics/", pages.home),
    path("topic/<int:pk>/", pages.topic),
    path("task/<int:pk>/", pages.task),
    path("scores/", pages.scores),
    # действия
    path("task/<int:pk>/draft/", api.draft),
    path("task/<int:pk>/check/", api.check),
    path("task/<int:pk>/submit/", api.submit),
    path("event/", api.event),
]
