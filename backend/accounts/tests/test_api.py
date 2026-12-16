from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient


class AccountTests(TestCase):
    def test_register_login_profile_and_private_cv(self):
        c = APIClient()
        res = c.post("/api/auth/register/", {"email": "Bo@Example.com", "password": "correct-horse-9"}, format="json")
        self.assertEqual(res.status_code, 201)
        res = c.post("/api/auth/login/", {"email": "bo@example.com", "password": "correct-horse-9"}, format="json")
        token = res.json()["token"]
        self.assertEqual(c.get("/api/profile/").status_code, 401)
        c.credentials(HTTP_AUTHORIZATION="Token " + token)
        profile = c.get("/api/profile/").json()
        self.assertEqual(profile["email"], "bo@example.com")
        res = c.patch("/api/profile/", {"cv": SimpleUploadedFile("cv.pdf", b"%PDF"), "first_name": "Bo"},
                      format="multipart")
        self.assertEqual(res.json()["cv_name"], "cv.pdf")
        self.assertEqual(c.get("/api/profile/cv/").status_code, 200)
        self.assertEqual(APIClient().get("/api/profile/cv/").status_code, 401)
        self.assertEqual(c.get("/media/" + "cvs/").status_code, 404)
        c.patch("/api/profile/", {"clear_cv": True}, format="json")
        self.assertIsNone(c.get("/api/profile/").json()["cv_name"])
