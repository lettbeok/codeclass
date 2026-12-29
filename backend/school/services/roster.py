"""Состав класса."""
from ..models import Student, new_pin


def add_students(school_class, text):
    """Добавляет учеников из списка «Фамилия Имя [ПИН]», по одному на строке.
    Возвращает число добавленных и список ошибок; верные строки сохраняются, даже если есть ошибки."""
    existing = {(s.last_name.lower(), s.first_name.lower()) for s in school_class.students.filter(archived_at=None)}
    added, errors = [], []
    for line in text.splitlines():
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
        added.append(Student(school_class=school_class, last_name=last, first_name=first, pin=pin))
    Student.objects.bulk_create(added)
    return len(added), errors
