"""Передаёт классы, до которых никто не может добраться через сайт: python manage.py shareclasses --to anna --from petr"""
from django.core.management.base import BaseCommand, CommandError

from people.models import SchoolClass, Teacher


class Command(BaseCommand):
    help = "Открывает учителю классы коллеги, например уволившегося. Без --from: классы, у которых нет ни одного учителя."

    def add_arguments(self, parser):
        parser.add_argument("--to", required=True, help="Логин учителя, который получит классы")
        parser.add_argument("--from", dest="source", help="Логин учителя, чьи классы передать")

    def handle(self, *args, **options):
        def find(username):
            try:
                return Teacher.objects.get(username=username)
            except Teacher.DoesNotExist:
                raise CommandError(f"Нет учителя с логином {username}.") from None

        teacher = find(options["to"])
        source = find(options["source"]) if options["source"] else None
        classes = list(SchoolClass.objects.filter(teachers=source).exclude(teachers=teacher))
        teacher.classes.add(*classes)
        self.stdout.write(self.style.SUCCESS(f"Открыто классов: {len(classes)}. {', '.join(map(str, classes))}".strip()))
