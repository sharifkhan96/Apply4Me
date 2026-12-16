from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import Profile, SavedAnswer

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(required=False, allow_blank=True, max_length=100)
    last_name = serializers.CharField(required=False, allow_blank=True, max_length=100)

    def validate_email(self, value):
        value = value.lower().strip()
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate(self, attrs):
        validate_password(attrs["password"], User(username=attrs["email"], email=attrs["email"]))
        return attrs

    def create(self, data):
        user = User.objects.create_user(username=data["email"], email=data["email"], password=data["password"],
                                        first_name=data.get("first_name", ""), last_name=data.get("last_name", ""))
        profile = user.profile
        profile.email = data["email"]
        profile.first_name = data.get("first_name", "")
        profile.last_name = data.get("last_name", "")
        profile.save()
        return user


class ProfileSerializer(serializers.ModelSerializer):
    completeness = serializers.IntegerField(read_only=True)
    full_name = serializers.CharField(read_only=True)
    age = serializers.IntegerField(read_only=True)
    cv_name = serializers.SerializerMethodField()
    cv_url = serializers.SerializerMethodField()
    clear_cv = serializers.BooleanField(write_only=True, required=False)

    class Meta:
        model = Profile
        exclude = ["id", "user"]
        read_only_fields = ["autofill_key", "updated_at"]
        extra_kwargs = {"cv": {"write_only": True, "required": False}}

    def get_cv_name(self, obj):
        return obj.cv.name.rsplit("/", 1)[-1] if obj.cv else None

    def get_cv_url(self, obj):
        return "/api/profile/cv/" if obj.cv else None

    def validate_cv(self, file):
        if file and file.size > 8 * 1024 * 1024:
            raise serializers.ValidationError("CV must be under 8 MB.")
        if file and not file.name.lower().endswith((".pdf", ".doc", ".docx", ".odt", ".txt", ".rtf")):
            raise serializers.ValidationError("Upload a PDF, Word, ODT, RTF or text file.")
        return file

    def update(self, instance, data):
        if data.pop("clear_cv", False) and instance.cv:
            instance.cv.delete(save=False)
            instance.cv = None
        elif data.get("cv") and instance.cv:
            instance.cv.delete(save=False)
        return super().update(instance, data)


class SavedAnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = SavedAnswer
        fields = ["id", "question", "answer", "use_count", "last_used_at", "created_at"]
        read_only_fields = ["use_count", "last_used_at", "created_at"]


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name", "date_joined"]
