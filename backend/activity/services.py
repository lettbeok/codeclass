"""Запись действий ученика: копирование, вставка, уход со страницы."""
import math
import uuid
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from core.errors import ServiceError

from .models import Event

MAX_TEXT = 2000
MAX_NUMBER = 86400
KINDS = [kind for kind, _ in Event.KINDS]


def close_page_leaves(student, task):
    """Ученик снова открыл задачу, с которой уходил: проставляем длительность ухода."""
    now = timezone.now()
    for event in Event.objects.filter(student=student, task=task, kind=Event.CLOSE, duration=None):
        event.duration = max((now - event.started_at).total_seconds(), 0)
        event.save(update_fields=["duration"])


def record(student, topic, task, data):
    """data: сырой JSON от monitor.js фронтенда, доверять ему нельзя."""
    kind = data.get("kind")
    try:
        event_id = uuid.UUID(str(data.get("uuid")))
    except ValueError:
        event_id = None
    if event_id is None or topic is None or kind not in KINDS:
        raise ServiceError("bad event")

    text = str(data.get("text") or "")
    duration = _number(data, "duration")
    defaults = {
        "student": student, "topic": topic, "task": task, "kind": kind, "duration": duration,
        "started_at": timezone.now() - timedelta(seconds=_number(data, "ago") or 0),
        "text": text[:MAX_TEXT], "length": int(_number(data, "length") or len(text)),
        "from_site": data.get("fromSite") is True,
    }
    # Событие «ушёл» приходит дважды: сразу и при возвращении, уже с длительностью.
    with transaction.atomic():
        event, created = Event.objects.get_or_create(uuid=event_id, defaults=defaults)
        if not created and event.student_id == student.id and duration is not None:
            event.duration, event.kind = duration, kind
            event.save(update_fields=["duration", "kind"])
    return event


def _number(data, name):
    try:
        value = float(data[name])
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    return min(max(value, 0), MAX_NUMBER) if math.isfinite(value) else None
