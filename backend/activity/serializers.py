from core.serializers import moment


def event(obj):
    return {"id": obj.id, "kind": obj.kind, "kind_label": obj.get_kind_display(), "started_at": moment(obj.started_at),
            "is_away": obj.is_away, "is_suspicious": obj.is_suspicious, "duration_text": obj.duration_text,
            "length": obj.length, "from_site": obj.from_site, "text": obj.text}


def event_row(obj):
    return {**event(obj), "student": str(obj.student), "school_class": str(obj.student.school_class),
            "place": str(obj.task or obj.topic or ""), "is_theory": obj.task_id is None}
