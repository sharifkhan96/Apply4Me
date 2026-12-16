import json
from datetime import date
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.test import TestCase

from applications.engine.command import parse_command
from applications.engine.discover import extract_event, find_registration_form, parse_google_form
from applications.engine.mapper import map_fields


class CommandTests(TestCase):
    def test_url(self):
        self.assertEqual(parse_command("apply to https://lu.ma/abc123 please").url, "https://lu.ma/abc123")

    def test_bare_domain(self):
        self.assertEqual(parse_command("register me at eventbrite.com/e/123").url, "https://eventbrite.com/e/123")

    def test_spoken_commands(self):
        cases = {
            "Hey, apply for me to the AI Tinkerers Berlin meetup": "AI Tinkerers Berlin meetup",
            "make an application for HackZurich 2026": "HackZurich 2026",
            "Hey Apply4Me, can you register me for Web Summit Lisbon please": "Web Summit Lisbon",
            "sign me up for PyCon US": "PyCon US",
            "Founders Night Berlin": "Founders Night Berlin",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                parsed = parse_command(raw)
                self.assertIsNone(parsed.url)
                self.assertEqual(parsed.query, expected)

    def test_email_is_not_a_url(self):
        self.assertIsNone(parse_command("apply for me to DevFest, my mail is a@b.com").url)


FORM_HTML = """
<html><head><title>X</title>
<script type="application/ld+json">{"@type":"Event","name":"Hack Night","startDate":"2027-01-10T18:00:00+01:00",
"location":{"@type":"Place","name":"Hub","address":{"addressLocality":"Berlin"}}}</script></head><body>
<form action="/search"><input name="q"></form>
<form method="post" action="/register">
 <input type="hidden" name="csrf" value="t0k">
 <label for="f">First Name</label><input id="f" name="fname" required>
 <label for="l">Surname</label><input id="l" name="lname" required>
 <input type="email" name="contact" placeholder="Your email" required>
 <label>Date of birth <input type="date" name="dob"></label>
 <fieldset><legend>Current status</legend>
   <label><input type="radio" name="st" value="s">Student</label>
   <label><input type="radio" name="st" value="w">Working professional</label></fieldset>
 <label for="u">University</label><input id="u" name="uni">
 <label for="y">Which year are you in?</label>
 <select id="y" name="yr"><option value="">Choose</option><option value="1">First year</option>
   <option value="2">Second year</option><option value="3">Third year</option></select>
 <label for="w">Why do you want to join?</label><textarea id="w" name="why" required></textarea>
 <label><input type="checkbox" name="tos" required> I agree to the terms</label>
 <input type="file" name="cvfile"><button>Register</button>
</form></body></html>"""


def make_profile(**overrides):
    data = dict(first_name="Ada", middle_name="", last_name="Lovelace", preferred_name="", email="ada@example.com",
                phone="+49 123", date_of_birth=date(2003, 5, 1), gender="", pronouns="", nationality="",
                address="", city="Berlin", postal_code="", country="Germany", job_title="", company="",
                industry="", university="TU Berlin", degree="BSc", field_of_study="Computer Science",
                study_year="2", student_id="", linkedin_url="", github_url="", website_url="", twitter_handle="",
                bio="", dietary_restrictions="", tshirt_size="", accessibility_needs="",
                emergency_contact_name="", emergency_contact_phone="", graduation_year=2027,
                years_experience=None, occupation_status="student", cv=None, is_student=True, title="",
                passport_number="", passport_expiry=None, passport_country="", frequent_flyer="", railcard="",
                railcard_number="", seat_preference="")
    data.update(overrides)
    p = SimpleNamespace(**data)
    p.full_name = f"{p.first_name} {p.last_name}"
    p.age = 23
    p.get_occupation_status_display = lambda: "Student"
    return p


class DiscoverAndMapTests(TestCase):
    def test_event_details(self):
        event = extract_event(FORM_HTML, "https://x.test/e")
        self.assertEqual(event["title"], "Hack Night")
        self.assertIn("Berlin", event["location"])

    def test_picks_registration_form_and_maps(self):
        form = find_registration_form(FORM_HTML, "https://x.test/e")
        self.assertEqual(form["action"], "https://x.test/register")
        self.assertEqual(form["hidden"], {"csrf": "t0k"})
        answers = [SimpleNamespace(id=1, question="Why do you want to attend?",
                                   answer="I build things and {event_title} sounds great.")]
        fields = {f["name"]: f for f in map_fields(form["fields"], make_profile(), answers, "Hack Night")}
        self.assertEqual(fields["fname"]["value"], "Ada")
        self.assertEqual(fields["lname"]["value"], "Lovelace")
        self.assertEqual(fields["contact"]["value"], "ada@example.com")
        self.assertEqual(fields["dob"]["value"], "2003-05-01")
        self.assertEqual(fields["st"]["value"], "s")
        self.assertEqual(fields["uni"]["value"], "TU Berlin")
        self.assertEqual(fields["yr"]["value"], "2")
        self.assertEqual(fields["why"]["value"], "I build things and Hack Night sounds great.")
        self.assertEqual(fields["why"]["source"], "saved")
        self.assertIsNone(fields["tos"]["value"])  # never auto-consent
        self.assertTrue(fields["tos"]["consent"])

    def test_professional_radio(self):
        form = find_registration_form(FORM_HTML, "https://x.test/e")
        profile = make_profile(occupation_status="employed", is_student=False)
        profile.get_occupation_status_display = lambda: "Employed"
        fields = {f["name"]: f for f in map_fields(form["fields"], profile)}
        self.assertEqual(fields["st"]["value"], "w")


class GoogleFormTests(TestCase):
    def test_parse(self):
        data = [None, [
            "Form description",
            [
                [111, "Full name", None, 0, [[1001, None, 1]]],
                [112, "Are you a student?", None, 2, [[1002, [["Yes"], ["No"]], 1]]],
                [113, "Date of birth", None, 9, [[1003, None, 0]]],
                [114, "Section", None, 8, None],
                [115, "Interests", None, 4, [[1005, [["AI"], ["Web"]], 0]]],
            ],
            None, None, None, None, None, None, "Hack Day Signup", [None, None, None, None, None, None, 1],
        ], "/forms", "Hack Day Signup"]
        html = f"<script>var FB_PUBLIC_LOAD_DATA_ = {json.dumps(data)};</script>" \
               '<input type="hidden" name="fbzx" value="-123">'
        form = parse_google_form(html, "https://docs.google.com/forms/d/e/ABC/viewform?usp=sf_link")
        self.assertEqual(form["action"], "https://docs.google.com/forms/d/e/ABC/formResponse")
        self.assertEqual(form["hidden"]["fbzx"], "-123")
        self.assertEqual(form["hidden"]["pageHistory"], "0,1")
        names = [f["name"] for f in form["fields"]]
        self.assertEqual(names, ["entry.1001", "entry.1002", "entry.1003", "entry.1005"])
        mapped = {f["name"]: f for f in map_fields(form["fields"], make_profile())}
        self.assertEqual(mapped["entry.1001"]["value"], "Ada Lovelace")
        self.assertEqual(mapped["entry.1003"]["value"], "2003-05-01")
