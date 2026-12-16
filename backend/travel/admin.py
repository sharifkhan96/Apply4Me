from django.contrib import admin

from .models import RailFare, Watch


@admin.register(Watch)
class WatchAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "kind", "active", "next_check_at", "best_price")
    list_filter = ("kind", "active")


@admin.register(RailFare)
class RailFareAdmin(admin.ModelAdmin):
    list_display = ("origin", "destination", "ticket_type", "price", "railcard")
    search_fields = ("origin", "destination")
