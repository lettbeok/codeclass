"""Ответы на ошибки в формате API. Подключены в config/urls.py и config/settings.py."""
from .common import fail


def not_found(request, exception=None):
    return fail("Не найдено. Возможно, эту запись убрали или у вас нет к ней доступа.", 404)


def forbidden(request, exception=None):
    return fail("Недостаточно прав для этого действия.", 403)


def server_error(request):
    return fail("Ошибка на сайте. Попробуйте ещё раз или позовите учителя.", 500)


def csrf_failure(request, reason=""):
    return fail("Страница устарела. Обновите её и попробуйте ещё раз.", 403)
