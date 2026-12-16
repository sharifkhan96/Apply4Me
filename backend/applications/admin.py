from django.contrib import admin

from .models import Application, DemoRegistration


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("event_title", "user", "platform", "status", "created_at")
    list_filter = ("status", "platform")
    search_fields = ("event_title", "url", "user__email")


@admin.register(DemoRegistration)
class DemoRegistrationAdmin(admin.ModelAdmin):
    list_display = ("id", "created_at", "cv_name")
