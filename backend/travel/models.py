from django.conf import settings
from django.db import models


class Watch(models.Model):
    """Something Apply4Me keeps an eye on and emails you about.

    release: "tickets/registration open at <time>" (optionally repeating)
    flight:  cheapest fare for a route with flexible dates and airports
    rail:    UK train journey: Advance-fare release reminder + split-ticket check
    """

    class Kind(models.TextChoices):
        RELEASE = "release", "Release alert"
        FLIGHT = "flight", "Flight deal"
        RAIL = "rail", "Train"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="watches")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    title = models.CharField(max_length=200)
    url = models.URLField(max_length=1000, blank=True)
    params = models.JSONField(default=dict, blank=True)
    active = models.BooleanField(default=True)

    next_check_at = models.DateTimeField(null=True, blank=True, db_index=True)
    last_checked_at = models.DateTimeField(null=True, blank=True)
    best_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, blank=True)
    best_offer = models.JSONField(default=dict, blank=True)
    history = models.JSONField(default=list, blank=True, help_text="[{at, price}] newest last")
    last_notified_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    last_notified_at = models.DateTimeField(null=True, blank=True)
    message = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-active", "next_check_at"]

    def __str__(self):
        return self.title


class RailFare(models.Model):
    """Imported UK rail fares (from the Rail Data Marketplace fares feed or any CSV export)."""

    origin = models.CharField(max_length=3, db_index=True, help_text="CRS code, e.g. MAN")
    destination = models.CharField(max_length=3, db_index=True)
    ticket_type = models.CharField(max_length=60)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    railcard = models.CharField(max_length=40, blank=True)

    class Meta:
        indexes = [models.Index(fields=["origin", "destination"])]
