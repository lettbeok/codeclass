def task_row(task, work=None):
    """Задача в списке. work: словарь works.serializers.work_state, если список смотрит ученик."""
    return {"id": task.id, "title": task.title, "is_graded": task.is_graded, "is_published": task.is_published,
            "work": work}


def topic_form(topic):
    return {"id": topic.id, "title": topic.title, "order": topic.order, "content": topic.content,
            "classes": [c.id for c in topic.classes.all()], "is_published": topic.is_published}


def task_form(task):
    return {"id": task.id, "title": task.title, "kind": task.kind, "order": task.order, "statement": task.statement,
            "starter_code": task.starter_code, "criteria": task.criteria, "max_score": task.max_score, "is_published": task.is_published,
            "tests": [{"id": t.id, "stdin": t.stdin, "expected": t.expected, "is_hidden": t.is_hidden}
                      for t in task.tests.all()]}
