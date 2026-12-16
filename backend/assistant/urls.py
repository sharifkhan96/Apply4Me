from django.urls import path

from . import views

urlpatterns = [
    path("", views.conversation),
    path("chat/", views.chat),
    path("reset/", views.reset),
    path("draft/", views.draft),
    path("status/", views.status),
]
