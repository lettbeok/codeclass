"""Встроенная админка Django на /admin/: прямая работа с таблицами. Таблицы подключают admin.py приложений.
Правила сайта (архив, свои классы учителя) здесь не действуют, поэтому входит только суперпользователь
и только с компьютера, где запущен сайт: пароль не ходит по школьной сети и его нельзя подбирать с других мест."""
from django.contrib.admin import AdminSite
from django.contrib.admin.forms import AdminAuthenticationForm
from django.core.exceptions import ValidationError
from django.http import HttpResponseForbidden

from core.http import is_local


class SuperuserLoginForm(AdminAuthenticationForm):
    def confirm_login_allowed(self, user):
        if not (user.is_active and user.is_superuser):
            raise ValidationError("Войти может только суперпользователь.", code="invalid_login")


class Site(AdminSite):
    site_title = site_header = "CodeClass: база данных"
    index_title = "Таблицы"
    login_form = SuperuserLoginForm

    def has_permission(self, request):
        return is_local(request) and request.user.is_active and request.user.is_superuser

    def login(self, request, extra_context=None):
        if not is_local(request):
            return HttpResponseForbidden("Админка открывается только на компьютере, где запущен сайт.",
                                         content_type="text/plain; charset=utf-8")
        return super().login(request, extra_context)
