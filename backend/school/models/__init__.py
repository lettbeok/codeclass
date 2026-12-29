"""Все модели доступны как school.models.X. Новую модель нужно добавить сюда, иначе Django её не увидит."""
from .activity import Event
from .courses import Task, TestCase, Topic
from .people import SchoolClass, Student, new_pin
from .works import Work

__all__ = ["Event", "SchoolClass", "Student", "Task", "TestCase", "Topic", "Work", "new_pin"]
