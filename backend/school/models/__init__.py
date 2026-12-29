"""Все модели доступны как school.models.X. Новую модель нужно добавить сюда, иначе Django её не увидит."""
from .activity import Event
from .courses import Task, TestCase, Topic
from .people import SchoolClass, Student, Teacher, new_pin
from .works import Attempt, Work

__all__ = ["Attempt", "Event", "SchoolClass", "Student", "Task", "Teacher", "TestCase", "Topic", "Work", "new_pin"]
