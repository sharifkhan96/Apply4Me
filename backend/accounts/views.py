from django.conf import settings
from django.contrib.auth import authenticate
from django.http import FileResponse, Http404
from rest_framework import generics, permissions, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from .serializers import ProfileSerializer, RegisterSerializer, SavedAnswerSerializer, UserSerializer


class AuthThrottle(AnonRateThrottle):
    rate = "20/min"

    def allow_request(self, request, view):
        return True if settings.TESTING else super().allow_request(request, view)


def _auth_payload(user):
    token, _ = Token.objects.get_or_create(user=user)
    return {"token": token.key, "user": UserSerializer(user).data}


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([AuthThrottle])
def register(request):
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.save()
    return Response(_auth_payload(user), status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([AuthThrottle])
def login(request):
    email = (request.data.get("email") or "").lower().strip()
    user = authenticate(username=email, password=request.data.get("password") or "")
    if not user:
        return Response({"detail": "Wrong email or password."}, status=status.HTTP_400_BAD_REQUEST)
    return Response(_auth_payload(user))


@api_view(["POST"])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET"])
def me(request):
    return Response(UserSerializer(request.user).data)


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfileSerializer
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_object(self):
        return self.request.user.profile


@api_view(["POST"])
def rotate_autofill_key(request):
    request.user.profile.rotate_autofill_key()
    return Response({"autofill_key": request.user.profile.autofill_key})


class SavedAnswerViewSet(viewsets.ModelViewSet):
    serializer_class = SavedAnswerSerializer

    def get_queryset(self):
        return self.request.user.saved_answers.all()

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


@api_view(["GET"])
def download_cv(request):
    profile = request.user.profile
    if not profile.cv:
        raise Http404("No CV uploaded.")
    return FileResponse(profile.cv.open("rb"), as_attachment=True, filename=profile.cv.name.rsplit("/", 1)[-1])
