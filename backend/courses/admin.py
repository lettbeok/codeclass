from django.contrib import admin

from .models import Task, TestCase, Topic

NOT_ARCHIVED = ("archived_at", admin.EmptyFieldListFilter)


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ["title", "order", "is_published", "archived_at"]
    list_filter = ["is_published", NOT_ARCHIVED]
    search_fields = ["title"]
    filter_horizontal = ["classes"]


class TestInline(admin.StackedInline):
    model = TestCase
    extra = 0


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ["title", "topic", "kind", "max_score", "is_published", "archived_at"]
    list_filter = ["topic", "kind", NOT_ARCHIVED]
    list_select_related = ["topic"]
    search_fields = ["title"]
    inlines = [TestInline]


@admin.register(TestCase)
class TestCaseAdmin(admin.ModelAdmin):
    list_display = ["id", "task", "stdin", "expected", "is_hidden"]
    list_filter = ["is_hidden", "task"]
    list_select_related = ["task"]
