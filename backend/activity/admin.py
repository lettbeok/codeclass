from django.contrib import admin

from .models import Event


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ["started_at", "student", "kind", "topic", "task", "duration", "length"]
    list_filter = ["kind", "student__school_class"]
    list_select_related = ["student", "topic", "task"]
    search_fields = ["student__last_name", "student__first_name"]
    autocomplete_fields = ["student", "topic", "task"]
