"""Чтение журнала действий."""
from django.db.models import Count, Q, Sum

from ..models import Event

GROUPS = {"paste": [Event.PASTE], "copy": [Event.COPY, Event.CUT], "away": Event.AWAY}


def events(class_id=None, student_id=None, group=""):
    items = Event.objects.all()
    if class_id:
        items = items.filter(student__school_class_id=class_id)
    if student_id:
        items = items.filter(student_id=student_id)
    if group in GROUPS:
        items = items.filter(kind__in=GROUPS[group])
    return items


def summary(items):
    return items.aggregate(
        copies=Count("id", filter=Q(kind__in=[Event.COPY, Event.CUT])),
        pastes=Count("id", filter=Q(kind=Event.PASTE)),
        outside=Count("id", filter=Q(kind=Event.PASTE, from_site=False)),
        aways=Count("id", filter=Q(kind__in=[Event.TAB, Event.WINDOW])),
        away_time=Sum("duration", filter=Q(kind__in=[Event.TAB, Event.WINDOW])))
