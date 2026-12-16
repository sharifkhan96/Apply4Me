from django.conf import settings
from django.db import models


class Application(models.Model):
    class Status(models.TextChoices):
        NEEDS_INPUT = "needs_input", "Needs your input"
        READY = "ready", "Ready to submit"
        SUBMITTED = "submitted", "Submitted"
        FAILED = "failed", "Failed"
        NEEDS_BROWSER = "needs_browser", "Open in browser"
        AUTOFILLED = "autofilled", "Autofilled in browser"
        SCHEDULED = "scheduled", "Scheduled"
        RUNNING = "running", "Applying now"
        CANCELLED = "cancelled", "Cancelled"

    class Platform(models.TextChoices):
        GOOGLE_FORMS = "google_forms", "Google Forms"
        MICROSOFT_FORMS = "microsoft_forms", "Microsoft Forms"
        HTML_FORM = "html_form", "Web form"
        BROWSER = "browser", "Browser automation"
        BOOKMARKLET = "bookmarklet", "Autofill bookmarklet"
        UNKNOWN = "unknown", "Unknown"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="applications")
    url = models.URLField(max_length=1000)
    command = models.CharField(max_length=500, blank=True, help_text="What the user typed or said.")
    platform = models.CharField(max_length=20, choices=Platform.choices, default=Platform.UNKNOWN)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEEDS_INPUT)

    event_title = models.CharField(max_length=300, blank=True)
    event_start = models.DateTimeField(null=True, blank=True)
    event_end = models.DateTimeField(null=True, blank=True)
    event_location = models.CharField(max_length=300, blank=True)
    event_image = models.URLField(max_length=1000, blank=True)
    event_description = models.TextField(blank=True)

    form = models.JSONField(default=dict, blank=True, help_text="Discovered form: action, method, fields.")
    fields = models.JSONField(default=list, blank=True, help_text="Mapped fields with proposed values.")
    submitted_values = models.JSONField(default=dict, blank=True)
    response_code = models.PositiveSmallIntegerField(null=True, blank=True)
    message = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    is_favorite = models.BooleanField(default=False)

    # Scheduled ("apply for me on Friday at 10:00") runs
    scheduled_for = models.DateTimeField(null=True, blank=True, db_index=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    last_attempt_at = models.DateTimeField(null=True, blank=True)
    notify_email = models.BooleanField(default=True)
    notified_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    submitted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.event_title or self.url

    @property
    def missing_required(self):
        return [f for f in self.fields if f.get("required") and f.get("value") in (None, "", [])
                and f.get("type") != "file"]


class DemoRegistration(models.Model):
    """Submissions to the built-in demo event, so people can try Apply4Me safely."""

    data = models.JSONField(default=dict)
    cv_name = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
