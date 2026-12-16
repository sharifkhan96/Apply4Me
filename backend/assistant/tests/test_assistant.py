from unittest import mock

from django.contrib.auth import get_user_model
from django.test import LiveServerTestCase, TestCase
from rest_framework.test import APIClient

from assistant import llm
from travel.models import Watch


def client():
    c = APIClient()
    token = c.post("/api/auth/register/", {"email": "ada@example.com", "password": "correct-horse-9"},
                   format="json").json()["token"]
    c.credentials(HTTP_AUTHORIZATION="Token " + token)
    return c


def say(c, text):
    res = c.post("/api/assistant/chat/", {"message": text}, format="json")
    assert res.status_code == 200, res.content
    return res.json()["messages"]


class InterviewTests(TestCase):
    def test_asks_and_saves_without_any_model(self):
        c = client()
        with mock.patch("assistant.llm.installed_models", return_value=[]):
            msgs = say(c, "can you ask me questions to complete my profile?")
            self.assertIn("first name", msgs[-1]["content"])
            say(c, "Ada")
            say(c, "my last name is Lovelace")
            msgs = say(c, "skip")  # phone
            self.assertIn("born", msgs[-1]["content"])
            say(c, "1st May 2003")
            say(c, "I live in Manchester")
            say(c, "United Kingdom")
            msgs = say(c, "I'm a student")
            self.assertIn("university", msgs[-1]["content"].lower())
            say(c, "University of Manchester")
            msgs = say(c, "banana")  # computer science? fine, free text
            msgs = say(c, "second year, so 2")
            msgs = say(c, "stop")
            self.assertIn("complete", msgs[-1]["content"])
        p = get_user_model().objects.get().profile
        self.assertEqual((p.first_name, p.last_name, p.city), ("Ada", "Lovelace", "Manchester"))
        self.assertEqual(p.date_of_birth.isoformat(), "2003-05-01")
        self.assertEqual(p.occupation_status, "student")
        self.assertEqual(p.study_year, "2")
        self.assertEqual(p.phone, "")

    def test_bad_answer_is_asked_again(self):
        c = client()
        say(c, "interview me")
        say(c, "Ada"); say(c, "Lovelace")
        msgs = say(c, "call me maybe")  # phone without digits
        self.assertIn("another way", msgs[-1]["content"])


class FactualAnswerTests(TestCase):
    def test_answers_from_data_without_model(self):
        c = client()
        user = get_user_model().objects.get()
        from django.utils import timezone
        from datetime import timedelta
        from applications.models import Application
        Application.objects.create(user=user, url="https://x.test/a", event_title="Hack Night", status="submitted")
        Application.objects.create(user=user, url="https://x.test/b", event_title="Bike project", status="scheduled",
                                   scheduled_for=timezone.now() + timedelta(days=1))
        with mock.patch("assistant.llm.chat") as chat:
            applied = say(c, "What have I applied to so far?")[-1]
            scheduled = say(c, "what's scheduled next?")[-1]
            watches = say(c, "do I have any alerts?")[-1]
        chat.assert_not_called()
        self.assertEqual({a["title"] for a in applied["actions"]}, {"Hack Night", "Bike project"})
        self.assertIn("Bike project", scheduled["content"])
        self.assertIn("No alerts", watches["content"])


class ChatWithModelTests(TestCase):
    def test_model_reply_and_guarded_tools(self):
        c = client()
        calls = [
            {"content": "", "tool_calls": [
                {"function": {"name": "update_profile", "arguments": {"field": "university", "value": "MIT"}}},
                {"function": {"name": "update_profile", "arguments": {"field": "city", "value": "Leeds"}}}]},
            {"content": "Saved that for you!"},
        ]
        with mock.patch("assistant.llm.pick_model", return_value="test-model"), \
                mock.patch("assistant.llm.chat", side_effect=calls) as chat:
            msgs = say(c, "btw I moved to Leeds last month")
        p = get_user_model().objects.get().profile
        self.assertEqual(p.city, "Leeds")          # the user said it
        self.assertEqual(p.university, "")         # the model invented it: refused
        self.assertEqual(msgs[-1]["content"], "Saved that for you!")
        self.assertIn("Leeds", msgs[-1]["actions"][0]["text"])
        system = chat.call_args_list[0][0][0][0]["content"]
        self.assertIn("Apply4Me assistant", system)

    def test_release_alert_tool_needs_reminder_words(self):
        c = client()
        tool = {"content": "", "tool_calls": [{"function": {"name": "create_release_alert", "arguments": {
            "title": "Bike project", "at": "2030-06-01T11:00:00"}}}]}
        with mock.patch("assistant.llm.chat", side_effect=[tool, {"content": "ok"}, tool, {"content": "ok"}]):
            say(c, "what's the weather")
            self.assertEqual(Watch.objects.count(), 0)
            say(c, "remind me when bike applications open on 1 June 2030 at 11")
        self.assertEqual(Watch.objects.get().title, "Bike project")

    def test_no_model_is_graceful(self):
        c = client()
        with mock.patch("assistant.llm.installed_models", return_value=[]):
            msgs = say(c, "what can you do?")
        self.assertIn("isn't running", msgs[-1]["content"])

    def test_draft(self):
        c = client()
        c.patch("/api/profile/", {"first_name": "Ada", "bio": "CS student who builds small tools."}, format="json")
        with mock.patch("assistant.llm.chat", return_value={"content": '"I love building tools."'}) as chat:
            res = c.post("/api/assistant/draft/", {"question": "Why do you want to attend?", "event_title": "Hack Night"},
                         format="json")
        self.assertEqual(res.json()["draft"], "I love building tools.")
        self.assertIn("CS student", chat.call_args[0][0][1]["content"])
        with mock.patch("assistant.llm.installed_models", return_value=[]):
            self.assertEqual(c.post("/api/assistant/draft/", {"question": "Why?"}, format="json").status_code, 503)


class ChatApplyTests(LiveServerTestCase):
    def test_paste_a_link_in_chat(self):
        c = client()
        msgs = say(c, f"apply for me to {self.live_server_url}/demo/event/")
        action = msgs[-1]["actions"][0]
        self.assertEqual(action["type"], "application")
        self.assertEqual(action["title"], "Founders & Builders Night — Berlin")
