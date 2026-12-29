import json
import uuid
from datetime import timedelta

import markdown
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.safestring import mark_safe
from django.views.decorators.http import require_POST

from .auth import get_student, student_required
from .checking import compare
from .models import Event, SchoolClass, Student, Task, Topic, Work

MAX_FAILED = 5
LOCK_MINUTES = 5
MAX_CODE = 100_000
MAX_EVENT_TEXT = 2000


def render_markdown(text):
    # Теорию пишут только учителя, поэтому HTML в ней разрешён.
    return mark_safe(markdown.markdown(text, extensions=["fenced_code", "tables", "sane_lists"]))


def read_json(request):
    try:
        data = json.loads(request.body)
    except ValueError:
        data = None
    return data if isinstance(data, dict) else {}


# ---------- вход ----------

def login(request):
    if get_student(request):
        return redirect("home")
    error = ""
    chosen = {"school_class": request.POST.get("school_class", ""), "student": request.POST.get("student", "")}
    if request.method == "POST":
        pk = chosen["student"]
        with transaction.atomic():
            student = Student.objects.filter(pk=pk).first() if pk.isdigit() else None
            if student is None:
                error = "Выберите класс и свою фамилию."
            elif student.is_locked:
                error = f"Слишком много ошибок. Подождите {LOCK_MINUTES} минут или позовите учителя."
            elif request.POST.get("pin", "") != student.pin:
                student.failed_logins += 1
                error = "Неверный ПИН-код. Попробуйте ещё раз."
                if student.failed_logins >= MAX_FAILED:
                    student.failed_logins = 0
                    student.locked_until = timezone.now() + timedelta(minutes=LOCK_MINUTES)
                    error = f"Слишком много ошибок. Подождите {LOCK_MINUTES} минут или позовите учителя."
                student.save(update_fields=["failed_logins", "locked_until"])
            else:
                student.failed_logins, student.locked_until = 0, None
                student.save(update_fields=["failed_logins", "locked_until"])
        if not error:
            request.session.flush()
            request.session["student_id"] = student.pk
            return redirect("home")
    return render(request, "school/login.html", {
        "classes": SchoolClass.objects.all(), "error": error, "chosen": chosen})


def api_students(request, class_id):
    students = Student.objects.filter(school_class_id=class_id)
    return JsonResponse({"students": [{"id": s.id, "name": str(s)} for s in students]})


@require_POST
def logout(request):
    request.session.flush()
    return redirect("login")


# ---------- страницы ----------

def attach_works(tasks, student):
    works = {w.task_id: w for w in Work.objects.filter(student=student, task__in=tasks)} if student else {}
    for task in tasks:
        task.work = works.get(task.id)
    return tasks


@student_required
def home(request):
    student = get_student(request)
    topics = list(Topic.visible_to(student).prefetch_related("tasks"))
    for topic in topics:
        topic.task_list = attach_works([t for t in topic.tasks.all() if t.is_published], student)
        topic.done = sum(bool(t.work and t.work.submitted_at) for t in topic.task_list)
    return render(request, "school/home.html", {"topics": topics})


def find_topic(request, pk):
    """Тема для ученика или, в режиме просмотра, для учителя."""
    student = get_student(request)
    if student:
        return get_object_or_404(Topic.visible_to(student), pk=pk), student
    if request.user.is_authenticated:
        return get_object_or_404(Topic, pk=pk), None
    return None, None


def find_task(request, pk):
    task = get_object_or_404(Task.objects.select_related("topic"), pk=pk)
    topic, student = find_topic(request, task.topic_id)
    if student and not task.is_published:
        raise Http404
    return (task if topic else None), student


def topic(request, pk):
    obj, student = find_topic(request, pk)
    if obj is None:
        return redirect("login")
    tasks = obj.tasks.all() if student is None else obj.tasks.filter(is_published=True)
    return render(request, "school/topic.html", {
        "topic": obj, "content": render_markdown(obj.content), "tasks": attach_works(list(tasks), student),
        "preview": student is None})


def task(request, pk):
    obj, student = find_task(request, pk)
    if obj is None:
        return redirect("login")
    work = Work.objects.get_or_create(student=student, task=obj, defaults={"code": obj.starter_code})[0] \
        if student else None
    tests = list(obj.tests.all())
    return render(request, "school/task.html", {
        "task": obj, "statement": render_markdown(obj.statement), "work": work, "preview": student is None,
        "examples": [t for t in tests if not t.is_hidden],
        "locked": bool(work and obj.is_graded and work.submitted_at),
        "config": {
            "taskId": obj.id, "graded": obj.is_graded, "preview": student is None,
            "locked": bool(work and obj.is_graded and work.submitted_at),
            "code": work.code if work else obj.starter_code, "starter": obj.starter_code,
            "tests": [{"id": t.id, "stdin": t.stdin, "hidden": t.is_hidden} for t in tests],
        }})


@student_required
def scores(request):
    works = Work.objects.filter(
        student=get_student(request), task__kind=Task.GRADED, submitted_at__isnull=False,
    ).select_related("task__topic").order_by("-submitted_at")
    return render(request, "school/scores.html", {"works": works})


# ---------- решение задач ----------

@require_POST
@student_required
def api_draft(request, pk):
    task, student = find_task(request, pk)
    code = str(read_json(request).get("code", ""))[:MAX_CODE]
    works = Work.objects.filter(student=student, task=task)
    if task.is_graded:
        works = works.filter(submitted_at=None)
    return JsonResponse({"saved": bool(works.update(code=code))})


@require_POST
def api_check(request, pk):
    """Проверка без сохранения: примеры для ученика, все тесты для учителя."""
    task, student = find_task(request, pk)
    if task is None:
        return JsonResponse({"error": "Войдите на сайт заново."}, status=401)
    tests = task.tests.all() if student is None else task.tests.filter(is_hidden=False)
    outputs = read_json(request).get("outputs")
    return JsonResponse({"results": compare(tests, outputs if isinstance(outputs, dict) else {},
                                           reveal=student is None)})


@require_POST
@student_required
def api_submit(request, pk):
    task, student = find_task(request, pk)
    data = read_json(request)
    outputs = data.get("outputs")
    with transaction.atomic():
        work, _ = Work.objects.get_or_create(student=student, task=task)
        if task.is_graded and work.submitted_at:
            return JsonResponse({"error": "Эта работа уже сдана."}, status=409)
        results = compare(task.tests.all(), outputs if isinstance(outputs, dict) else {})
        work.code = str(data.get("code", ""))[:MAX_CODE]
        work.submitted_at = timezone.now()
        work.attempts += 1
        work.set_results(sum(r["ok"] for r in results), len(results))
        work.save()
    return JsonResponse({"results": results, "passed": work.passed, "total": work.total,
                         "score": work.auto_score if task.is_graded else None})


# ---------- учёт действий ----------

@require_POST
@student_required
def api_event(request):
    data, student = read_json(request), get_student(request)
    now = timezone.now()

    def number(name):
        try:
            return min(max(float(data[name]), 0), 86400)
        except (KeyError, TypeError, ValueError):
            return None

    def pk(name):
        return data[name] if isinstance(data.get(name), int) else None

    topic = Topic.visible_to(student).filter(pk=pk("topic")).first()
    task = Task.objects.filter(pk=pk("task"), topic=topic).first() if topic else None
    kind = data.get("kind")

    if kind == "opened":      # ученик снова открыл задачу, с которой уходил
        for event in Event.objects.filter(student=student, task=task, kind=Event.CLOSE, duration=None):
            event.duration = max((now - event.started_at).total_seconds(), 0)
            event.save(update_fields=["duration"])
        return JsonResponse({"ok": True})

    try:
        event_id = uuid.UUID(str(data.get("uuid")))
    except ValueError:
        event_id = None
    if event_id is None or topic is None or kind not in dict(Event.KINDS):
        return JsonResponse({"error": "bad event"}, status=400)

    text = str(data.get("text") or "")
    defaults = {"topic": topic, "task": task, "kind": kind,
                "started_at": now - timedelta(seconds=number("ago") or 0),
                "text": text[:MAX_EVENT_TEXT], "length": int(number("length") or len(text)),
                "from_site": data.get("fromSite") is True}
    duration = number("duration")
    # Событие «ушёл» приходит дважды: сразу и при возвращении, уже с длительностью.
    with transaction.atomic():
        event, created = Event.objects.get_or_create(
            uuid=event_id, defaults={**defaults, "student": student, "duration": duration})
        if not created and event.student_id == student.id and duration is not None:
            event.duration, event.kind = duration, kind
            event.save(update_fields=["duration", "kind"])
    return JsonResponse({"ok": True})
