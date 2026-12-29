"""Адреса тем, задач и архива. Ученик открывает темы и задачи через works: там его прогресс."""
from django.urls import path

from people.teacher_views import restore

from . import teacher_views
from .models import Task, Topic

urlpatterns = [
    path("teacher/setup/", teacher_views.setup),
    path("teacher/topics/", teacher_views.topics),
    path("teacher/topic/new/", teacher_views.topic_new),
    path("teacher/topic/<int:pk>/", teacher_views.topic),
    path("teacher/topic/<int:topic_id>/task/new/", teacher_views.task_new),
    path("teacher/task/<int:pk>/", teacher_views.task),
    path("teacher/archive/", teacher_views.archive),
    path("teacher/topic/<int:pk>/restore/", restore, {"model": Topic}),
    path("teacher/task/<int:pk>/restore/", restore, {"model": Task}),
]
