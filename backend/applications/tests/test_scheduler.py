"""Scheduled applications: run at the chosen time, retry until the form opens, then email."""
from datetime import timedelta
from unittest import mock

from django.core import mail
from django.test import LiveServerTestCase
from django.utils import timezone
from rest_framework.test import APIClient

from applications.engine.scheduler import run_due
from applications.models import Application, DemoRegistration


class ScheduledApplyTests(LiveServerTestCase):
    def setUp(self):
        self.api = APIClient()
        token = self.api.post("/api/auth/register/", {
            "email": "ada@example.com", "password": "correct-horse-9", "first_name": "Ada", "last_name": "Lovelace",
        }, format="json").json()["token"]
        self.api.credentials(HTTP_AUTHORIZATION="Token " + token)
        self.api.patch("/api/profile/", {"occupation_status": "student", "university": "TU Berlin"}, format="json")
        self.url = f"{self.live_server_url}/demo/event/"

    def schedule(self, minutes=30, url=None):
        when = (timezone.now() + timedelta(minutes=minutes)).isoformat()
        res = self.api.post("/api/apply/", {"command": f"apply for me to {url or self.url}", "scheduled_for": when},
                            format="json")
        self.assertEqual(res.status_code, 201, res.content)
        return res.json()["application"]

    def test_runs_at_the_scheduled_time_and_emails(self):
        app = self.schedule()
        self.assertEqual(app["status"], "scheduled")
        self.assertEqual(app["event_title"], "Founders & Builders Night — Berlin")  # previewed now
        consent = next(f for f in app["fields"] if f["name"] == "agree_coc")
        # Answer the one question ahead of time; nothing is sent yet.
        res = self.api.post(f"/api/applications/{app['id']}/prepare/", {"values": {"agree_coc": True}}, format="json")
        self.assertEqual(res.json()["status"], "scheduled")
        self.assertEqual(DemoRegistration.objects.count(), 0)

        self.assertEqual(run_due(), 0)  # not due yet
        self.assertEqual(run_due(now=timezone.now() + timedelta(minutes=31)), 1)

        app = Application.objects.get(pk=app["id"])
        self.assertEqual(app.status, "submitted", app.message)
        self.assertEqual(DemoRegistration.objects.get().data["agree_coc"], "yes")
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("You're in", mail.outbox[0].subject)
        self.assertEqual(mail.outbox[0].to, ["ada@example.com"])
        self.assertIn(f"/applications/{app.pk}", mail.outbox[0].body)
        self.assertIsNotNone(consent)

    def test_missing_answer_stops_and_emails(self):
        app = self.schedule(minutes=0)
        run_due(now=timezone.now() + timedelta(seconds=5))
        app = Application.objects.get(pk=app["id"])
        self.assertEqual(app.status, "needs_input")
        self.assertEqual(DemoRegistration.objects.count(), 0)
        self.assertIn("One answer needed", mail.outbox[0].subject)
        self.assertIn("code of conduct", mail.outbox[0].alternatives[0][0])

    def test_retries_until_registration_opens(self):
        closed = {"platform": "unknown", "url": self.url, "form": None, "event": {"title": "Launch Day"},
                  "message": "No form found in the page's HTML."}
        with mock.patch("applications.engine.service._discover", return_value=closed):
            app = self.schedule(minutes=0)
            self.assertEqual(app["status"], "scheduled")
            t0 = timezone.now() + timedelta(seconds=5)
            run_due(now=t0)
            app_obj = Application.objects.get(pk=app["id"])
            self.assertEqual(app_obj.status, "scheduled")  # will retry
            self.assertEqual(app_obj.attempts, 1)
            self.assertEqual(run_due(now=t0 + timedelta(minutes=1)), 0)  # waits between retries
        # Registration opens: the real page now has the form. Consent remembered as a saved answer.
        self.api.post("/api/answers/", {"question": "I agree to the code of conduct", "answer": "yes"}, format="json")
        self.assertEqual(run_due(now=t0 + timedelta(minutes=6)), 1)
        app_obj.refresh_from_db()
        self.assertEqual(app_obj.status, "submitted", app_obj.message)
        self.assertEqual(app_obj.attempts, 2)
        self.assertEqual(len(mail.outbox), 1)

    def test_gives_up_after_the_window_and_emails(self):
        closed = {"platform": "unknown", "url": self.url, "form": None, "event": {}, "message": "No form found."}
        with mock.patch("applications.engine.service._discover", return_value=closed):
            app = self.schedule(minutes=0)
            run_due(now=timezone.now() + timedelta(hours=2))
        app = Application.objects.get(pk=app["id"])
        self.assertEqual(app.status, "needs_browser")
        self.assertEqual(len(mail.outbox), 1)

    def test_cancel_and_reschedule(self):
        app = self.schedule()
        res = self.api.post(f"/api/applications/{app['id']}/cancel/", format="json")
        self.assertEqual(res.json()["status"], "cancelled")
        self.assertEqual(run_due(now=timezone.now() + timedelta(days=1)), 0)
        later = (timezone.now() + timedelta(days=2)).isoformat()
        res = self.api.post(f"/api/applications/{app['id']}/reschedule/", {"scheduled_for": later}, format="json")
        self.assertEqual(res.json()["status"], "scheduled")
        past = (timezone.now() - timedelta(days=1)).isoformat()
        res = self.api.post("/api/apply/", {"command": self.url, "scheduled_for": past}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(len(mail.outbox), 0)
