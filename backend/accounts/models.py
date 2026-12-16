import secrets
from datetime import date

from django.conf import settings
from django.db import models


def cv_upload_path(instance, filename):
    return f"cvs/user_{instance.user_id}/{filename}"


def new_autofill_key():
    return secrets.token_urlsafe(32)


class Profile(models.Model):
    class Occupation(models.TextChoices):
        STUDENT = "student", "Student"
        EMPLOYED = "employed", "Employed"
        SELF_EMPLOYED = "self_employed", "Self-employed / Founder"
        STUDENT_EMPLOYED = "student_employed", "Student & working"
        SEEKING = "seeking", "Looking for work"
        OTHER = "other", "Other"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")

    # Identity
    first_name = models.CharField(max_length=100, blank=True)
    middle_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100, blank=True)
    preferred_name = models.CharField(max_length=100, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=40, blank=True)
    pronouns = models.CharField(max_length=40, blank=True)
    nationality = models.CharField(max_length=80, blank=True)

    # Location
    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    country = models.CharField(max_length=100, blank=True)

    # Work
    occupation_status = models.CharField(max_length=20, choices=Occupation.choices, blank=True)
    job_title = models.CharField(max_length=150, blank=True)
    company = models.CharField(max_length=150, blank=True)
    industry = models.CharField(max_length=100, blank=True)
    years_experience = models.PositiveSmallIntegerField(null=True, blank=True)

    # Education
    university = models.CharField(max_length=200, blank=True)
    degree = models.CharField(max_length=100, blank=True)
    field_of_study = models.CharField(max_length=150, blank=True)
    study_year = models.CharField(max_length=30, blank=True)
    graduation_year = models.PositiveSmallIntegerField(null=True, blank=True)
    student_id = models.CharField(max_length=60, blank=True)

    # Online presence
    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    website_url = models.URLField(blank=True)
    twitter_handle = models.CharField(max_length=60, blank=True)
    bio = models.TextField(blank=True)

    # Event logistics
    dietary_restrictions = models.CharField(max_length=200, blank=True)
    tshirt_size = models.CharField(max_length=10, blank=True)
    accessibility_needs = models.CharField(max_length=255, blank=True)
    emergency_contact_name = models.CharField(max_length=120, blank=True)
    emergency_contact_phone = models.CharField(max_length=40, blank=True)

    # Travel
    title = models.CharField(max_length=10, blank=True, help_text="Mr, Ms, Mx, Dr…")
    passport_number = models.CharField(max_length=30, blank=True)
    passport_expiry = models.DateField(null=True, blank=True)
    passport_country = models.CharField(max_length=80, blank=True, help_text="Issuing country")
    frequent_flyer = models.CharField(max_length=200, blank=True, help_text="e.g. BA 12345678, LH 992000")
    railcard = models.CharField(max_length=60, blank=True, help_text="e.g. 16-25 Railcard")
    railcard_number = models.CharField(max_length=40, blank=True)
    seat_preference = models.CharField(max_length=20, blank=True)

    cv = models.FileField(upload_to=cv_upload_path, null=True, blank=True)

    # Preferences
    auto_submit = models.BooleanField(
        default=False, help_text="Submit right away when every required field is filled."
    )
    autofill_key = models.CharField(max_length=64, unique=True, default=new_autofill_key)

    updated_at = models.DateTimeField(auto_now=True)

    COMPLETENESS_FIELDS = [
        "first_name", "last_name", "email", "phone", "date_of_birth", "city", "country",
        "occupation_status", "linkedin_url", "bio", "cv",
    ]

    def __str__(self):
        return f"Profile of {self.user}"

    @property
    def full_name(self):
        return " ".join(p for p in [self.first_name, self.middle_name, self.last_name] if p)

    @property
    def age(self):
        if not self.date_of_birth:
            return None
        today = date.today()
        dob = self.date_of_birth
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

    @property
    def is_student(self):
        return self.occupation_status in {self.Occupation.STUDENT, self.Occupation.STUDENT_EMPLOYED}

    @property
    def completeness(self):
        required = list(self.COMPLETENESS_FIELDS)
        if self.is_student:
            required += ["university", "field_of_study", "study_year"]
        elif self.occupation_status in {self.Occupation.EMPLOYED, self.Occupation.SELF_EMPLOYED}:
            required += ["job_title", "company"]
        filled = sum(1 for f in required if getattr(self, f))
        return round(100 * filled / len(required))

    def rotate_autofill_key(self):
        self.autofill_key = new_autofill_key()
        self.save(update_fields=["autofill_key"])


class SavedAnswer(models.Model):
    """A reusable answer to a custom question ("Why do you want to attend?").

    Answers may contain {placeholders}: {first_name}, {last_name}, {full_name},
    {event_title}, {university}, {company}, {job_title}.
    """

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_answers")
    question = models.CharField(max_length=500)
    answer = models.TextField()
    use_count = models.PositiveIntegerField(default=0)
    last_used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-use_count", "-created_at"]

    def __str__(self):
        return self.question[:60]
