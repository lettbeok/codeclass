from django.urls import path

from . import student_views, teacher_views

urlpatterns = [
    path("event/", student_views.event),
    path("teacher/activity/", teacher_views.activity),
]
