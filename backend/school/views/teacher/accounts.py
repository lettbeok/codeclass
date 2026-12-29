"""Вход учителя. Добавить ещё одного учителя через сайт нельзя, только командой createteacher на сервере."""
from django.contrib import auth
from django.views.decorators.http import require_POST

from ...forms import TeacherForm
from ...services import teachers as service
from ..common import fail, invalid, ok, read_json


@require_POST
def setup(request):
    """Создание первого учителя. Доступно только на компьютере, где запущен сайт."""
    if service.is_configured():
        return fail("Учётная запись учителя уже создана.", 409)
    if request.META.get("REMOTE_ADDR") not in ("127.0.0.1", "::1"):
        return fail("Первую учётную запись можно создать только на компьютере, где запущен сайт.", 403)
    form = TeacherForm(read_json(request))
    if not form.is_valid():
        return invalid(form)
    auth.login(request, service.create_first_teacher(form))
    return ok()


@require_POST
def login(request):
    throttle = service.LoginThrottle(request.META.get("REMOTE_ADDR"))
    if throttle.blocked:
        return fail("Слишком много попыток. Подождите 5 минут.", 429)
    data = read_json(request)
    user = auth.authenticate(request, username=str(data.get("username", "")), password=str(data.get("password", "")))
    if user is None or not service.is_teacher(user):
        throttle.fail()
        return fail("Неверный логин или пароль.")
    throttle.reset()
    request.session.flush()
    auth.login(request, user)
    return ok()


@require_POST
def logout(request):
    auth.logout(request)
    return ok()
