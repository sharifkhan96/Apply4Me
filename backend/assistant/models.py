from django.conf import settings
from django.db import models


class Conversation(models.Model):
    """One running chat per person with the Apply4Me assistant."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conversation")
    messages = models.JSONField(default=list, blank=True, help_text="[{role, content, actions?, at}]")
    pending_field = models.CharField(max_length=60, blank=True, help_text="Profile field we just asked about.")
    interviewing = models.BooleanField(default=False)
    skipped = models.JSONField(default=list, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
