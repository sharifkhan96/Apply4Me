"""End-to-end: run the real server, point Apply4Me at the demo event, submit."""
import unittest

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.test import LiveServerTestCase, override_settings
from rest_framework.test import APIClient

from applications.engine import browser
from applications.models import Application, DemoRegistration


class LiveApplyTests(LiveServerTestCase):
    def setUp(self):
        self.client_api = APIClient()
        response = self.client_api.post("/api/auth/register/", {
            "email": "ada@example.com", "password": "correct-horse-9", "first_name": "Ada", "last_name": "Lovelace",
        }, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        self.client_api.credentials(HTTP_AUTHORIZATION="Token " + response.json()["token"])
        self.client_api.patch("/api/profile/", {
            "occupation_status": "student", "university": "TU Berlin", "study_year": "2",
            "linkedin_url": "https://linkedin.com/in/ada", "date_of_birth": "2003-05-01",
        }, format="json")
        user = get_user_model().objects.get(username="ada@example.com")
        user.profile.cv.save("ada_cv.pdf", ContentFile(b"%PDF-1.4 demo"), save=True)

    def tearDown(self):
        for user in get_user_model().objects.all():
            if user.profile.cv:
                user.profile.cv.delete(save=False)

    def test_html_form_review_then_submit(self):
        url = f"{self.live_server_url}/demo/event/"
        res = self.client_api.post("/api/apply/", {"command": f"apply for me to {url}"}, format="json")
        self.assertEqual(res.status_code, 201, res.content)
        app = res.json()["application"]
        self.assertEqual(app["platform"], "html_form")
        self.assertEqual(app["event_title"], "Founders & Builders Night — Berlin")
        self.assertEqual(app["status"], "needs_input")  # code-of-conduct checkbox needs a human yes
        fields = {f["name"]: f for f in app["fields"]}
        self.assertEqual(fields["first_name"]["value"], "Ada")
        self.assertEqual(fields["status"]["value"], "student")
        self.assertEqual(fields["study_year"]["value"], "2nd year")

        res = self.client_api.post(f"/api/applications/{app['id']}/submit/", {
            "values": {"agree_coc": True, "motivation": "Meet builders."}, "remember": ["agree_coc"],
        }, format="json")
        self.assertEqual(res.json()["status"], "submitted", res.json()["message"])
        reg = DemoRegistration.objects.get()
        self.assertEqual(reg.data["email"], "ada@example.com")
        self.assertEqual(reg.data["organization"], "TU Berlin")
        self.assertEqual(reg.cv_name, "ada_cv.pdf")

        # Remembered consent + auto-submit: the second time is fully hands-free.
        self.client_api.patch("/api/profile/", {"auto_submit": True}, format="json")
        res = self.client_api.post("/api/apply/", {"command": url}, format="json")
        self.assertEqual(res.json()["application"]["status"], "submitted")
        self.assertIn("already_applied", res.json())
        self.assertEqual(DemoRegistration.objects.count(), 2)

        cal = self.client_api.get("/api/applications/calendar/")
        self.assertIn(b"BEGIN:VEVENT", cal.content)

    @unittest.skipUnless(browser.available(), "browser engine not installed")
    def test_javascript_form_through_real_browser(self):
        self.client_api.post("/api/answers/", {"question": "I agree to the code of conduct", "answer": "yes"},
                             format="json")
        self.client_api.patch("/api/profile/", {"auto_submit": True}, format="json")
        res = self.client_api.post("/api/apply/", {"command": f"{self.live_server_url}/demo/event/js/"},
                                   format="json")
        app = res.json()["application"]
        self.assertEqual(app["platform"], "browser")
        self.assertEqual(app["status"], "submitted", app["message"])
        reg = DemoRegistration.objects.get()
        self.assertEqual(reg.data["first_name"], "Ada")
        self.assertEqual(reg.data["status"], "student")
        self.assertEqual(reg.data["organization"], "TU Berlin")
        self.assertEqual(reg.cv_name, "ada_cv.pdf")

    def test_autofill_bookmarklet_endpoint(self):
        key = self.client_api.get("/api/profile/").json()["autofill_key"]
        anon = APIClient()
        res = anon.post("/api/autofill/map/", {"url": "https://x.test/e", "title": "T", "fields": [
            {"key": "a4m-0", "name": "a4m-0", "label": "Given name", "type": "text"},
            {"key": "a4m-1", "name": "a4m-1", "label": "Which university?", "type": "text", "required": True},
        ]}, format="json", HTTP_X_AUTOFILL_KEY=key)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["values"], {"a4m-0": "Ada", "a4m-1": "TU Berlin"})
        self.assertEqual(res["Access-Control-Allow-Origin"], "*")
        self.assertEqual(Application.objects.get().status, "autofilled")
        self.assertEqual(anon.post("/api/autofill/map/", {"fields": []}, format="json",
                                   HTTP_X_AUTOFILL_KEY="x" * 30).status_code, 403)
