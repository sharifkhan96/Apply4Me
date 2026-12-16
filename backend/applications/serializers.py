from rest_framework import serializers

from .models import Application


class ApplicationSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    platform_label = serializers.CharField(source="get_platform_display", read_only=True)
    missing_count = serializers.SerializerMethodField()
    autofilled_count = serializers.SerializerMethodField()

    class Meta:
        model = Application
        exclude = ["user", "form"]
        read_only_fields = [f for f in [
            "url", "command", "platform", "status", "event_title", "event_start", "event_end", "event_location",
            "event_image", "event_description", "fields", "submitted_values", "response_code", "message",
            "created_at", "updated_at", "submitted_at",
        ]]

    def get_missing_count(self, obj):
        return len(obj.missing_required)

    def get_autofilled_count(self, obj):
        return sum(1 for f in obj.fields if f.get("source") in ("profile", "saved"))


class ApplicationListSerializer(ApplicationSerializer):
    class Meta(ApplicationSerializer.Meta):
        exclude = ["user", "form", "fields", "submitted_values", "event_description"]
