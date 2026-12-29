from django.urls import path

from ..views.teacher import accounts, activity, classes, courses, reviews

urlpatterns = [
    path("setup/", accounts.setup),
    path("login/", accounts.login),
    path("logout/", accounts.logout),
    path("classes/", classes.classes),
    path("class/<int:pk>/", classes.school_class),
    path("class/<int:pk>/students/", classes.students_add),
    path("student/<int:pk>/", classes.student),
    path("topics/", courses.topics),
    path("topic/new/", courses.topic_new),
    path("topic/<int:pk>/", courses.topic),
    path("topic/<int:topic_id>/task/new/", courses.task_new),
    path("task/<int:pk>/", courses.task),
    path("archive/", courses.archive),
    path("topic/<int:pk>/restore/", courses.topic_restore),
    path("task/<int:pk>/restore/", courses.task_restore),
    path("works/", reviews.works),
    path("work/<int:pk>/", reviews.work),
    path("work/<int:pk>/return/", reviews.work_return),
    path("work/<int:pk>/recheck/", reviews.work_recheck),
    path("activity/", activity.activity),
]
