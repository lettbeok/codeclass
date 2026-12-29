from django.urls import path

from ..models import SchoolClass, Student, Task, Topic
from ..views.teacher import accounts, activity, archive, classes, courses, reviews

urlpatterns = [
    path("setup/", accounts.setup),
    path("login/", accounts.login),
    path("logout/", accounts.logout),
    path("classes/", classes.classes),
    path("class/<int:pk>/", classes.school_class),
    path("class/<int:pk>/students/", classes.students_add),
    path("class/<int:pk>/teachers/", classes.teacher_add),
    path("class/<int:pk>/teachers/<int:teacher_id>/", classes.teacher_remove),
    path("student/<int:pk>/", classes.student),
    path("topics/", courses.topics),
    path("topic/new/", courses.topic_new),
    path("topic/<int:pk>/", courses.topic),
    path("topic/<int:topic_id>/task/new/", courses.task_new),
    path("task/<int:pk>/", courses.task),
    path("archive/", archive.archive),
    path("class/<int:pk>/restore/", archive.restore, {"model": SchoolClass}),
    path("student/<int:pk>/restore/", archive.restore, {"model": Student}),
    path("topic/<int:pk>/restore/", archive.restore, {"model": Topic}),
    path("task/<int:pk>/restore/", archive.restore, {"model": Task}),
    path("works/", reviews.works),
    path("work/<int:pk>/", reviews.work),
    path("work/<int:pk>/return/", reviews.work_return),
    path("work/<int:pk>/recheck/", reviews.work_recheck),
    path("activity/", activity.activity),
]
