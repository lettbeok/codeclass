"""Адреса людей: вход, классы, ученики. Описание для Swagger в openapi.py, запросы фронтенда в src/api/."""
from django.urls import path

from . import student_views, teacher_views
from .models import SchoolClass, Student

urlpatterns = [
    path("session/", student_views.session),
    path("classes/", student_views.classes),
    path("students/<int:class_id>/", student_views.students_of_class),
    path("login/", student_views.login),
    path("logout/", student_views.logout),
    # учитель
    path("teacher/login/", teacher_views.login),
    path("teacher/logout/", teacher_views.logout),
    path("teacher/classes/", teacher_views.classes),
    # Страница самого класса, teacher/class/<pk>/, в works: на ней баллы.
    path("teacher/class/<int:pk>/students/", teacher_views.student_add),
    path("teacher/class/<int:pk>/teachers/", teacher_views.teacher_add),
    path("teacher/class/<int:pk>/teachers/<int:teacher_id>/", teacher_views.teacher_remove),
    path("teacher/class/<int:pk>/restore/", teacher_views.restore, {"model": SchoolClass}),
    path("teacher/student/<int:pk>/", teacher_views.student),
    path("teacher/student/<int:pk>/restore/", teacher_views.restore, {"model": Student}),
]
