from datetime import timedelta
from uuid import uuid4

from django.utils import timezone

from activity.models import Event
from core.tests.base import SchoolTestCase


class EventTests(SchoolTestCase):
    def setUp(self):
        super().setUp()
        self.login_student()

    def send(self, **data):
        return self.post_json("/api/event/", {"topic": self.topic.pk, "task": self.practice.pk, **data})

    def test_paste(self):
        self.send(uuid=str(uuid4()), kind="paste", text="a" * 3000, length=3000, ago=60)
        event = Event.objects.get()
        self.assertEqual((len(event.text), event.length, event.is_suspicious), (2000, 3000, True))
        self.assertGreater(timezone.now() - event.started_at, timedelta(seconds=59))

    def test_away_is_updated_on_return(self):
        uid = str(uuid4())
        self.send(uuid=uid, kind="window")
        self.assertIsNone(Event.objects.get().duration)
        self.send(uuid=uid, kind="tab", duration=12.5)
        event = Event.objects.get()
        self.assertEqual((event.kind, event.duration), ("tab", 12.5))

    def test_other_student_cannot_change_event(self):
        uid = str(uuid4())
        self.send(uuid=uid, kind="window")
        self.login_as_other()
        self.send(uuid=uid, kind="tab", duration=1)
        self.assertIsNone(Event.objects.get().duration)

    def login_as_other(self):
        self.client.post("/api/logout/")
        self.login_student(self.other)

    def test_opened_closes_event(self):
        self.send(uuid=str(uuid4()), kind="close", ago=30)
        self.send(kind="opened")
        self.assertAlmostEqual(Event.objects.get().duration, 30, delta=2)

    def test_bad_events(self):
        for data in ({"uuid": "x", "kind": "tab"}, {"uuid": str(uuid4()), "kind": "nope"},
                     {"uuid": str(uuid4()), "kind": "tab", "topic": "1"}):
            self.assertEqual(self.send(**data).status_code, 400)
        self.assertFalse(Event.objects.exists())

    def test_nan_is_ignored(self):
        body = '{"topic": %d, "uuid": "%s", "kind": "tab", "ago": NaN, "length": NaN}' % (self.topic.pk, uuid4())
        self.assertEqual(self.post_json("/api/event/", body).status_code, 200)
