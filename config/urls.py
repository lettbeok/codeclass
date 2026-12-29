from django.urls import path

from school import student_views as s
from school import teacher_views as t

urlpatterns = [
    # ученик
    path("", s.home, name="home"),
    path("login/", s.login, name="login"),
    path("logout/", s.logout, name="logout"),
    path("topic/<int:pk>/", s.topic, name="topic"),
    path("task/<int:pk>/", s.task, name="task"),
    path("scores/", s.scores, name="scores"),
    path("api/students/<int:class_id>/", s.api_students, name="api_students"),
    path("api/task/<int:pk>/draft/", s.api_draft, name="api_draft"),
    path("api/task/<int:pk>/check/", s.api_check, name="api_check"),
    path("api/task/<int:pk>/submit/", s.api_submit, name="api_submit"),
    path("api/event/", s.api_event, name="api_event"),
    # учитель
    path("teacher/", t.home, name="teacher"),
    path("teacher/setup/", t.setup, name="teacher_setup"),
    path("teacher/login/", t.login, name="teacher_login"),
    path("teacher/logout/", t.logout, name="teacher_logout"),
    path("teacher/teachers/", t.teachers, name="teachers"),
    path("teacher/class/<int:pk>/", t.school_class, name="class"),
    path("teacher/class/<int:pk>/pins/", t.class_pins, name="class_pins"),
    path("teacher/class/<int:pk>/delete/", t.class_delete, name="class_delete"),
    path("teacher/student/<int:pk>/", t.student_edit, name="student_edit"),
    path("teacher/topics/", t.topics, name="topics"),
    path("teacher/topic/new/", t.topic_edit, name="topic_new"),
    path("teacher/topic/<int:pk>/", t.topic_edit, name="topic_edit"),
    path("teacher/topic/<int:pk>/delete/", t.topic_delete, name="topic_delete"),
    path("teacher/topic/<int:topic_id>/task/new/", t.task_edit, name="task_new"),
    path("teacher/task/<int:pk>/", t.task_edit, name="task_edit"),
    path("teacher/task/<int:pk>/delete/", t.task_delete, name="task_delete"),
    path("teacher/works/", t.works, name="works"),
    path("teacher/work/<int:pk>/", t.work, name="work"),
    path("teacher/work/<int:pk>/recheck/", t.work_recheck, name="work_recheck"),
    path("teacher/activity/", t.activity, name="activity"),
]
