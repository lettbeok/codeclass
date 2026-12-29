"""Вход учителя, классы и ученики. DELETE убирает в архив, вернуть запись можно через restore.
Добавить ещё одного учителя через сайт нельзя, только в админке или командой createteacher на сервере."""
from django.contrib import auth
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_http_methods, require_POST

from core.errors import ServiceError
from core.http import fail, invalid, ok, read_json, to_int
from core.serializers import option
from core.services import restore as restore_from_archive

from . import selectors, services
from .access import available, find_class
from .auth import get_teacher, teacher_required
from .forms import ClassForm, NewStudentForm, StudentForm
from .models import SchoolClass, Student, Teacher


@require_POST
def login(request):
    throttle = services.LoginThrottle(request.META.get("REMOTE_ADDR"))
    if throttle.blocked:
        return fail("Слишком много попыток. Подождите 5 минут.", 429)
    data = read_json(request)
    user = auth.authenticate(request, username=str(data.get("username", "")), password=str(data.get("password", "")))
    if user is None or not services.is_teacher(user):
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


@require_http_methods(["GET", "POST"])
@teacher_required
def classes(request):
    """Свои классы и создание нового."""
    if request.method == "POST":
        form = ClassForm(read_json(request))
        return ok(id=services.create_class(form, get_teacher(request)).pk) if form.is_valid() else invalid(form)
    return JsonResponse({"grades": list(SchoolClass.GRADES), "letters": list(SchoolClass.LETTERS), "classes": [
        {**option(c), "students": c.n} for c in selectors.classes_with_counts(get_teacher(request))]})


@require_POST
@teacher_required
def teacher_add(request, pk):
    """Открыть класс коллеге."""
    obj = find_class(request, pk)
    obj.teachers.add(get_object_or_404(Teacher, pk=to_int(read_json(request).get("teacher")), is_active=True))
    return ok()


@require_http_methods(["DELETE"])
@teacher_required
def teacher_remove(request, pk, teacher_id):
    """Убрать учителя из класса, в том числе себя."""
    obj = find_class(request, pk)
    try:
        services.remove_teacher(obj, get_object_or_404(obj.teachers, pk=teacher_id))
    except ServiceError as e:
        return fail(str(e), 409)
    return ok()


@require_POST
@teacher_required
def student_add(request, pk):
    form = NewStudentForm(read_json(request), instance=Student(school_class=find_class(request, pk)))
    return ok(id=form.save().pk) if form.is_valid() else invalid(form)


@require_http_methods(["PUT", "DELETE"])
@teacher_required
def student(request, pk):
    obj = get_object_or_404(available(Student.active(), get_teacher(request)), pk=pk)
    if request.method == "DELETE":
        obj.archive()
        return ok()
    form = StudentForm(read_json(request), instance=obj, teacher=get_teacher(request))
    if not form.is_valid():
        return invalid(form)
    obj = form.save(commit=False)
    obj.failed_logins, obj.locked_until = 0, None
    obj.save()
    return ok(school_class=obj.school_class_id)


@require_POST
@teacher_required
def restore(request, pk, model):
    """Общее для классов, учеников, тем и задач: model задан в urls.py."""
    try:
        restore_from_archive(get_object_or_404(available(model.archived(), get_teacher(request)), pk=pk))
    except ServiceError as e:
        return fail(str(e), 409)
    return ok()
