from django.urls import include, path
from rest_framework.routers import DefaultRouter

from accounts import views as account_views

from travel import views as travel_views

from . import demo, views

router = DefaultRouter()
router.register("applications", views.ApplicationViewSet, basename="application")
router.register("answers", account_views.SavedAnswerViewSet, basename="answer")
router.register("watches", travel_views.WatchViewSet, basename="watch")

api_urlpatterns = [
    path("auth/register/", account_views.register),
    path("auth/login/", account_views.login),
    path("auth/logout/", account_views.logout),
    path("auth/me/", account_views.me),
    path("profile/", account_views.ProfileView.as_view()),
    path("profile/cv/", account_views.download_cv),
    path("profile/autofill-key/rotate/", account_views.rotate_autofill_key),
    path("apply/", views.apply_command),
    path("stats/", views.stats),
    path("autofill/map/", views.autofill_map),
    path("autofill/bookmarklet.js", views.bookmarklet_js),
    path("travel/status/", travel_views.travel_status),
    path("travel/rail/split/", travel_views.rail_split),
    path("travel/rail/release/", travel_views.rail_release),
    path("assistant/", include("assistant.urls")),
    path("", include(router.urls)),
]

demo_urlpatterns = [
    path("event/", demo.demo_event, name="demo-event"),
    path("event/js/", demo.demo_event_js, name="demo-event-js"),
]
