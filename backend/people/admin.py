from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import Group, User

from .models import SchoolClass, Student, Teacher

NOT_ARCHIVED = ("archived_at", admin.EmptyFieldListFilter)

admin.site.unregister([User, Group])      # группы и отдельные права на сайте не используются


@admin.register(User, Teacher)
class AccountAdmin(UserAdmin):
    """Teacher входит на сайт и в админку, если он суперпользователь. User без Teacher только в админку."""
    list_display = ["username", "last_name", "first_name", "is_active", "is_superuser"]
    list_filter = ["is_active", "is_superuser"]
    filter_horizontal = []
    fieldsets = [(None, {"fields": [
        "username", "password", "last_name", "first_name", "is_active", "is_superuser", "last_login", "date_joined"]})]
    add_fieldsets = [(None, {"fields": ["username", "last_name", "first_name", "password1", "password2"]})]
    readonly_fields = ["last_login", "date_joined"]


@admin.register(SchoolClass)
class SchoolClassAdmin(admin.ModelAdmin):
    list_display = ["name", "archived_at"]
    list_filter = [NOT_ARCHIVED]
    search_fields = ["name"]
    filter_horizontal = ["teachers"]


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ["last_name", "first_name", "school_class", "pin", "archived_at"]
    list_filter = ["school_class", NOT_ARCHIVED]
    list_select_related = ["school_class"]
    search_fields = ["last_name", "first_name"]
