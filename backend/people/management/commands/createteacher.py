"""Добавляет учителя: python manage.py createteacher"""
from getpass import getpass

from django.core.management.base import BaseCommand, CommandError

from people.forms import TeacherForm


class Command(BaseCommand):
    help = "Создаёт учётную запись учителя."

    def handle(self, *args, **options):
        form = TeacherForm({
            "last_name": input("Фамилия: "), "first_name": input("Имя: "), "username": input("Логин: "),
            "password1": getpass("Пароль: "), "password2": getpass("Пароль ещё раз: ")})
        if not form.is_valid():
            raise CommandError("\n".join(e for errors in form.errors.values() for e in errors))
        self.stdout.write(self.style.SUCCESS(f"Учитель добавлен: {form.save()}"))
        self.stdout.write("Он видит только свои классы: создаст их сам, или коллега откроет ему доступ на странице класса.")
