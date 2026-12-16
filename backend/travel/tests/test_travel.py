from datetime import date, datetime, timedelta
from decimal import Decimal
from unittest import mock
from zoneinfo import ZoneInfo

from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from applications.engine.mapper import map_fields
from travel.engine.rail import cheapest_split
from travel.engine.schedule import next_release, rail_release_date
from travel.models import RailFare, Watch
from travel.watcher import run_due_watches

LONDON = ZoneInfo("Europe/London")


def client():
    c = APIClient()
    token = c.post("/api/auth/register/", {"email": "ada@example.com", "password": "correct-horse-9",
                                           "first_name": "Ada"}, format="json").json()["token"]
    c.credentials(HTTP_AUTHORIZATION="Token " + token)
    return c


class ScheduleTests(TestCase):
    def test_bike_project_first_and_fifteenth_at_eleven(self):
        params = {"repeat": "monthly", "days": [1, 15], "time": "11:00", "tz": "Europe/London"}
        after = datetime(2027, 1, 1, 11, 5, tzinfo=LONDON)
        nxt = next_release(params, after=after)
        self.assertEqual(nxt, datetime(2027, 1, 15, 11, 0, tzinfo=LONDON))
        self.assertEqual(next_release(params, after=nxt), datetime(2027, 2, 1, 11, 0, tzinfo=LONDON))
        early = next_release({**params, "lead_minutes": 5}, after=after)
        self.assertEqual(early, datetime(2027, 1, 15, 10, 55, tzinfo=LONDON))

    def test_one_off_in_the_past_is_none(self):
        self.assertIsNone(next_release({"repeat": "none", "at": "2020-01-01T10:00"}))

    def test_rail_release_twelve_weeks(self):
        self.assertEqual(rail_release_date(date(2027, 6, 1)), date(2027, 3, 9))


class SplitTicketTests(TestCase):
    def test_cheapest_partition(self):
        fares = {("MAN", "EUS"): (Decimal("90"), "Anytime"), ("MAN", "SOT"): (Decimal("20"), "Off-peak"),
                 ("SOT", "EUS"): (Decimal("45"), "Off-peak"), ("MAN", "MKC"): (Decimal("70"), "Off-peak"),
                 ("MKC", "EUS"): (Decimal("12"), "Off-peak"), ("SOT", "MKC"): (Decimal("30"), "Off-peak")}
        result = cheapest_split(["MAN", "SOT", "MKC", "EUS"], lambda a, b: fares.get((a, b)))
        self.assertEqual(result["total"], "62")
        self.assertEqual([(leg["from"], leg["to"]) for leg in result["legs"]], [("MAN", "SOT"), ("SOT", "MKC"), ("MKC", "EUS")])
        self.assertEqual(result["saving"], "28")
        self.assertTrue(result["is_split"])

    def test_api_uses_imported_fares(self):
        c = client()
        self.assertEqual(c.post("/api/travel/rail/split/", {"stations": "MAN,EUS"}, format="json").status_code, 400)
        RailFare.objects.bulk_create([RailFare(origin="MAN", destination="EUS", ticket_type="Off-peak", price=80),
                                      RailFare(origin="MAN", destination="CRE", ticket_type="Off-peak", price=10),
                                      RailFare(origin="EUS", destination="CRE", ticket_type="Off-peak", price=50)])
        res = c.post("/api/travel/rail/split/", {"stations": "MAN,CRE,EUS"}, format="json").json()
        self.assertEqual(res["total"], "60.00")  # EUS→CRE fare used in reverse
        self.assertEqual(res["saving"], "20.00")


class WatchTests(TestCase):
    def test_release_alert_emails_and_repeats(self):
        c = client()
        res = c.post("/api/watches/", {"kind": "release", "title": "Bike project applications",
                                       "url": "https://example.org/bike",
                                       "params": {"repeat": "monthly", "days": [1, 15], "time": "11:00",
                                                  "tz": "Europe/London"}}, format="json")
        self.assertEqual(res.status_code, 201, res.content)
        watch = Watch.objects.get()
        first = watch.next_check_at
        self.assertEqual(timezone.localtime(first, LONDON).hour, 11)
        self.assertEqual(run_due_watches(now=first + timedelta(seconds=1)), 1)
        watch.refresh_from_db()
        self.assertIn("Bike project", mail.outbox[0].subject)
        self.assertIn("https://example.org/bike", mail.outbox[0].alternatives[0][0])
        self.assertGreater(watch.next_check_at, first)
        self.assertTrue(watch.active)

    def test_validation(self):
        c = client()
        bad = c.post("/api/watches/", {"kind": "flight", "title": "x", "params": {"origins": "London",
                     "destinations": "JFK", "depart_date": "2030-01-01"}}, format="json")
        self.assertEqual(bad.status_code, 400)
        past = c.post("/api/watches/", {"kind": "rail", "title": "x", "params": {"origin": "Manchester",
                      "destination": "London", "travel_date": "2020-01-01"}}, format="json")
        self.assertEqual(past.status_code, 400)

    @override_settings(DUFFEL_ACCESS_TOKEN="duffel_test_x")
    def test_flight_deal_email_only_when_under_target_and_cheaper(self):
        c = client()
        depart = (date.today() + timedelta(days=60)).isoformat()
        c.post("/api/watches/", {"kind": "flight", "title": "Summer trip", "params": {
            "origins": "LHR, LGW", "destinations": "BCN", "depart_date": depart, "flex_days": 1,
            "max_price": 100}}, format="json")
        watch = Watch.objects.get()
        self.assertEqual(watch.params["origins"], ["LHR", "LGW"])
        prices = iter([Decimal("140"), Decimal("95"), Decimal("120")] * 3)

        def fake(origin, destination, d, r, adults, cabin):
            return [{"price": next(prices), "currency": "GBP", "airline": "Duffel Airways", "origin": origin,
                     "destination": destination, "depart": d.isoformat(), "return": None, "stops": 0}]

        with mock.patch("travel.engine.flights.search_once", side_effect=fake):
            run_due_watches(now=timezone.now() + timedelta(seconds=1))
            watch.refresh_from_db()
            self.assertEqual(watch.best_price, Decimal("95"))
            self.assertEqual(len(mail.outbox), 1)
            self.assertIn("GBP 95", mail.outbox[0].subject)
            # Next check finds the same price: no second email.
            prices = iter([Decimal("95")] * 9)
            run_due_watches(now=timezone.now() + timedelta(hours=7))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(len(Watch.objects.get().history), 2)


class TravelMappingTests(TestCase):
    def test_passenger_fields(self):
        from applications.tests.test_engine import make_profile
        profile = make_profile(title="Ms", passport_number="123456789", passport_expiry=date(2031, 4, 2),
                               passport_country="United Kingdom", frequent_flyer="BA 12345678",
                               railcard="16-25 Railcard", seat_preference="Window")
        fields = [
            {"key": "a", "name": "a", "label": "Title", "type": "select",
             "options": [{"value": "MR", "label": "Mr"}, {"value": "MS", "label": "Ms"}]},
            {"key": "b", "name": "b", "label": "Passport number", "type": "text"},
            {"key": "c", "name": "c", "label": "Passport expiry date", "type": "date"},
            {"key": "d", "name": "d", "label": "Date of birth", "type": "date"},
            {"key": "e", "name": "e", "label": "Frequent flyer number", "type": "text"},
            {"key": "f", "name": "f", "label": "Issuing country", "type": "text"},
            {"key": "g", "name": "g", "label": "Seat preference", "type": "text"},
            {"key": "h", "name": "h", "label": "Job title", "type": "text"},
        ]
        values = {f["key"]: f["value"] for f in map_fields(fields, profile)}
        self.assertEqual(values["a"], "MS")
        self.assertEqual(values["b"], "123456789")
        self.assertEqual(values["c"], "2031-04-02")
        self.assertEqual(values["d"], "2003-05-01")
        self.assertEqual(values["e"], "BA 12345678")
        self.assertEqual(values["f"], "United Kingdom")
        self.assertEqual(values["g"], "Window")
        self.assertIsNone(values["h"])  # "Job title" must not become "Ms"
