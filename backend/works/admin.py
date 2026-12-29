from django.contrib import admin

from .models import Attempt, Work


@admin.register(Work)
class WorkAdmin(admin.ModelAdmin):
    list_display = ["student", "task", "submitted_at", "passed", "total", "auto_score", "teacher_score", "attempts"]
    list_filter = ["student__school_class", "task"]
    list_select_related = ["student", "task"]
    search_fields = ["student__last_name", "student__first_name", "task__title"]
    autocomplete_fields = ["student", "task"]


@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display = ["work", "number", "submitted_at", "passed", "total", "auto_score", "teacher_score"]
    list_filter = ["work__student__school_class", "work__task"]
    list_select_related = ["work__student", "work__task"]
    search_fields = ["work__student__last_name", "work__student__first_name", "work__task__title"]
    autocomplete_fields = ["work"]
