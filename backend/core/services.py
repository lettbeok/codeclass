"""Возврат из архива."""
from django.core.exceptions import ValidationError
from django.db import transaction

from .errors import ServiceError


@transaction.atomic
def restore(obj):
    """Пока запись была в архиве, могли создать другую с тем же именем. Тогда бросает ServiceError."""
    obj.archived_at = None
    try:
        obj.validate_constraints()
    except ValidationError as e:
        raise ServiceError(" ".join(e.messages)) from e
    obj.save(update_fields=["archived_at"])
