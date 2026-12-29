"""Адреса сдач, баллов и проверки. Темы и задачи ученика тоже здесь: вместе с ними приходит его прогресс."""
from django.urls import path

from . import student_views, teacher_views

urlpatterns = [
    path("topics/", student_views.home),
    path("topic/<int:pk>/", student_views.topic),
    path("task/<int:pk>/", student_views.task),
    path("task/<int:pk>/draft/", student_views.draft),
    path("task/<int:pk>/check/", student_views.check),
    path("task/<int:pk>/submit/", student_views.submit),
    path("scores/", student_views.scores),
    # учитель
    path("teacher/class/<int:pk>/", teacher_views.school_class),
    path("teacher/works/", teacher_views.works),
    path("teacher/work/<int:pk>/", teacher_views.work),
    path("teacher/work/<int:pk>/return/", teacher_views.work_return),
    path("teacher/work/<int:pk>/recheck/", teacher_views.work_recheck),
]
