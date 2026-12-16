from django.contrib import admin

from .models import Profile, SavedAnswer


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "first_name", "last_name", "occupation_status", "updated_at")
    search_fields = ("user__email", "first_name", "last_name")
    exclude = ("autofill_key",)


@admin.register(SavedAnswer)
class SavedAnswerAdmin(admin.ModelAdmin):
    list_display = ("user", "question", "use_count")
