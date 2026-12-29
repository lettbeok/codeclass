from django.contrib import auth, messages
from django.contrib.auth.forms import BaseUserCreationForm
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .auth import teacher_required
from .checking import compare
from .demo import create_demo
from .forms import ClassForm, ReviewForm, StudentForm, TaskForm, TestFormSet, TopicForm
from .models import Event, SchoolClass, Student, Task, Topic, Work, new_pin
from .student_views import read_json, render_markdown


class TeacherForm(BaseUserCreationForm):
    class Meta:
        model = User
        fields = ["last_name", "first_name", "username"]


def pending_works():
    return Work.objects.filter(task__kind=Task.GRADED, submitted_at__isnull=False, checked_at=None)


# ---------- учётные записи ----------

def setup(request):
    """Создание первого учителя. Доступно только на компьютере, где запущен сайт."""
    if User.objects.exists():
        return redirect("teacher_login")
    if request.META.get("REMOTE_ADDR") not in ("127.0.0.1", "::1"):
        raise PermissionDenied
    form = TeacherForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.is_superuser = True
        user.save()
        create_demo()
        auth.login(request, user)
        messages.success(request, "Готово. Создайте первый класс. В «Темах» уже есть пример, его можно изменить или удалить.")
        return redirect("teacher")
    return render(request, "school/t_account.html", {"form": form, "title": "Первый запуск", "setup": True})


def login(request):
    if request.user.is_authenticated:
        return redirect("teacher")
    if not User.objects.exists():
        return redirect("teacher_setup")
    key = f"teacher-login-{request.META.get('REMOTE_ADDR')}"
    error = ""
    if request.method == "POST":
        if cache.get(key, 0) >= 10:
            error = "Слишком много попыток. Подождите 5 минут."
        else:
            user = auth.authenticate(request, username=request.POST.get("username"),
                                     password=request.POST.get("password"))
            if user:
                cache.delete(key)
                request.session.flush()
                auth.login(request, user)
                target = request.GET.get("next", "")
                return redirect(target if url_has_allowed_host_and_scheme(target, {request.get_host()}) else "teacher")
            cache.set(key, cache.get(key, 0) + 1, 300)
            error = "Неверный логин или пароль."
    return render(request, "school/t_login.html", {"error": error})


@require_POST
def logout(request):
    auth.logout(request)
    return redirect("teacher_login")


@teacher_required
def teachers(request):
    if not request.user.is_superuser:
        raise PermissionDenied
    form = TeacherForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Учитель добавлен.")
        return redirect("teachers")
    return render(request, "school/t_account.html", {
        "form": form, "title": "Учителя", "teachers": User.objects.order_by("last_name")})


# ---------- классы и ученики ----------

@teacher_required
def home(request):
    form = ClassForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        return redirect("class", form.save().pk)
    return render(request, "school/t_home.html", {
        "form": form, "classes": SchoolClass.objects.annotate(n=Count("students")),
        "pending": pending_works().select_related("student__school_class", "task").order_by("submitted_at")[:10],
        "pending_count": pending_works().count()})


@teacher_required
def school_class(request, pk):
    obj = get_object_or_404(SchoolClass, pk=pk)
    errors = []
    if request.method == "POST":
        existing = {(s.last_name.lower(), s.first_name.lower()) for s in obj.students.all()}
        added = []
        for line in request.POST.get("names", "").splitlines():
            parts = line.split()
            if not parts:
                continue
            pin = parts.pop() if parts[-1].isdecimal() else new_pin()
            if len(parts) < 2:
                errors.append(f"«{line.strip()}»: нужны фамилия и имя.")
                continue
            if len(pin) != 4 or not pin.isascii():
                errors.append(f"«{line.strip()}»: ПИН-код должен состоять из 4 цифр.")
                continue
            last, first = parts[0][:60], " ".join(parts[1:])[:60]
            if (last.lower(), first.lower()) in existing:
                errors.append(f"«{last} {first}» уже есть в этом классе.")
                continue
            existing.add((last.lower(), first.lower()))
            added.append(Student(school_class=obj, last_name=last, first_name=first, pin=pin))
        Student.objects.bulk_create(added)
        if added:
            messages.success(request, f"Добавлено учеников: {len(added)}.")
        if not errors:
            return redirect("class", pk)
    students = list(obj.students.all())
    tasks = list(Task.objects.filter(kind=Task.GRADED).filter(
        Q(topic__classes=None) | Q(topic__classes=obj)).distinct().order_by("topic__order", "topic_id", "order", "id"))
    works = {(w.student_id, w.task_id): w for w in
             Work.objects.filter(student__in=students, task__in=tasks, submitted_at__isnull=False)}
    for s in students:
        s.cells = [works.get((s.id, t.id)) for t in tasks]
    return render(request, "school/t_class.html", {"cls": obj, "students": students, "tasks": tasks, "errors": errors})


@teacher_required
def class_pins(request, pk):
    return render(request, "school/t_pins.html", {"cls": get_object_or_404(SchoolClass, pk=pk)})


@require_POST
@teacher_required
def class_delete(request, pk):
    get_object_or_404(SchoolClass, pk=pk).delete()
    messages.success(request, "Класс удалён.")
    return redirect("teacher")


@teacher_required
def student_edit(request, pk):
    student = get_object_or_404(Student, pk=pk)
    class_id = student.school_class_id
    if request.method == "POST" and "delete" in request.POST:
        student.delete()
        messages.success(request, "Ученик удалён.")
        return redirect("class", class_id)
    form = StudentForm(request.POST or None, instance=student)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.failed_logins, obj.locked_until = 0, None
        obj.save()
        messages.success(request, "Сохранено.")
        return redirect("class", obj.school_class_id)
    return render(request, "school/t_student.html", {"form": form, "class_id": class_id})


# ---------- темы и задачи ----------

@teacher_required
def topics(request):
    return render(request, "school/t_topics.html", {"topics": Topic.objects.prefetch_related("tasks", "classes")})


def next_order(queryset):
    last = queryset.order_by("-order").first()
    return last.order + 1 if last else 1


@teacher_required
def topic_edit(request, pk=None):
    obj = get_object_or_404(Topic, pk=pk) if pk else None
    form = TopicForm(request.POST or None, instance=obj,
                     initial=None if obj else {"order": next_order(Topic.objects.all())})
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        messages.success(request, "Тема сохранена.")
        return redirect("topic_edit", obj.pk)
    return render(request, "school/t_topic_form.html", {"form": form, "topic": obj})


@require_POST
@teacher_required
def topic_delete(request, pk):
    get_object_or_404(Topic, pk=pk).delete()
    messages.success(request, "Тема удалена.")
    return redirect("topics")


@teacher_required
def task_edit(request, pk=None, topic_id=None):
    obj = get_object_or_404(Task, pk=pk) if pk else None
    topic = obj.topic if obj else get_object_or_404(Topic, pk=topic_id)
    form = TaskForm(request.POST or None, instance=obj, initial=None if obj else {"order": next_order(topic.tasks)})
    formset = TestFormSet(request.POST or None, instance=obj or Task(topic=topic), prefix="tests")
    if request.method == "POST" and form.is_valid() and formset.is_valid():
        with transaction.atomic():
            task = form.save(commit=False)
            task.topic = topic
            task.save()
            formset.instance = task
            formset.save()
        messages.success(request, "Задача сохранена. Нажмите «Посмотреть и проверить», чтобы решить её самому.")
        return redirect("task_edit", task.pk)
    return render(request, "school/t_task_form.html", {"form": form, "formset": formset, "task": obj, "topic": topic})


@require_POST
@teacher_required
def task_delete(request, pk):
    task = get_object_or_404(Task, pk=pk)
    task.delete()
    messages.success(request, "Задача удалена.")
    return redirect("topic_edit", task.topic_id)


# ---------- проверка работ ----------

def int_param(request, name):
    value = request.GET.get(name, "")
    return int(value) if value.isdecimal() else None


@teacher_required
def works(request):
    class_id, show_all = int_param(request, "class"), request.GET.get("show") == "all"
    items = pending_works() if not show_all else Work.objects.filter(submitted_at__isnull=False)
    if class_id:
        items = items.filter(student__school_class_id=class_id)
    items = items.select_related("student__school_class", "task__topic").order_by("-submitted_at")
    return render(request, "school/t_works.html", {
        "page": Paginator(items, 50).get_page(request.GET.get("page")),
        "classes": SchoolClass.objects.all(), "class_id": class_id, "show_all": show_all})


def event_summary(events):
    return events.aggregate(
        copies=Count("id", filter=Q(kind__in=[Event.COPY, Event.CUT])),
        pastes=Count("id", filter=Q(kind=Event.PASTE)),
        outside=Count("id", filter=Q(kind=Event.PASTE, from_site=False)),
        aways=Count("id", filter=Q(kind__in=[Event.TAB, Event.WINDOW])),
        away_time=Sum("duration", filter=Q(kind__in=[Event.TAB, Event.WINDOW])))


@teacher_required
def work(request, pk):
    obj = get_object_or_404(Work.objects.select_related("student__school_class", "task__topic"), pk=pk)
    form = ReviewForm(request.POST or None, instance=obj, initial={"teacher_score": obj.score})
    if request.method == "POST":
        if "retry" in request.POST:
            Work.objects.filter(pk=pk).update(submitted_at=None, passed=0, total=0, auto_score=None,
                                              teacher_score=None, checked_at=None, checked_by=None)
            messages.success(request, "Работа возвращена ученику, он может сдать её ещё раз.")
            return redirect("works")
        if form.is_valid():
            obj = form.save(commit=False)
            obj.checked_at, obj.checked_by = timezone.now(), request.user
            obj.save(update_fields=["teacher_score", "comment", "checked_at", "checked_by"])
            messages.success(request, f"Оценка сохранена: {obj.student}, {obj.teacher_score} из 10.")
            return redirect("works")
    events = Event.objects.filter(student=obj.student, task=obj.task)
    return render(request, "school/t_work.html", {
        "work": obj, "form": form, "statement": render_markdown(obj.task.statement),
        "events": events.order_by("started_at")[:300], "summary": event_summary(events),
        "config": {"workId": obj.id, "code": obj.code,
                   "tests": [{"id": t.id, "stdin": t.stdin} for t in obj.task.tests.all()]}})


@require_POST
@teacher_required
def work_recheck(request, pk):
    """Повторный запуск тестов в браузере учителя: такой результат ученик подделать не может."""
    obj = get_object_or_404(Work, pk=pk, submitted_at__isnull=False)
    outputs = read_json(request).get("outputs")
    results = compare(obj.task.tests.all(), outputs if isinstance(outputs, dict) else {}, reveal=True)
    before = (obj.passed, obj.total)
    obj.set_results(sum(r["ok"] for r in results), len(results))
    obj.save(update_fields=["passed", "total", "auto_score"])
    return JsonResponse({"results": results, "passed": obj.passed, "total": obj.total, "score": obj.auto_score,
                         "changed": before != (obj.passed, obj.total)})


# ---------- журнал действий ----------

@teacher_required
def activity(request):
    class_id, student_id, kind = int_param(request, "class"), int_param(request, "student"), request.GET.get("kind", "")
    events = Event.objects.all()
    if class_id:
        events = events.filter(student__school_class_id=class_id)
    if student_id:
        events = events.filter(student_id=student_id)
    groups = {"paste": [Event.PASTE], "copy": [Event.COPY, Event.CUT], "away": Event.AWAY}
    if kind in groups:
        events = events.filter(kind__in=groups[kind])
    page = Paginator(events.select_related("student__school_class", "task", "topic"), 100).get_page(request.GET.get("page"))
    return render(request, "school/t_activity.html", {
        "page": page, "classes": SchoolClass.objects.all(), "class_id": class_id, "student_id": student_id, "kind": kind,
        "students": Student.objects.filter(school_class_id=class_id) if class_id else [], "summary": event_summary(events)})
