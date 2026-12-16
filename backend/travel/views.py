from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action, api_view
from rest_framework.response import Response

from .engine import flights
from .engine.rail import cheapest_split, fare_lookup, fares_loaded
from .engine.schedule import rail_release_date
from .models import Watch
from .serializers import WatchSerializer
from .watcher import initial_next_check, run_watch


class WatchViewSet(viewsets.ModelViewSet):
    serializer_class = WatchSerializer

    def get_queryset(self):
        return self.request.user.watches.all()

    def perform_create(self, serializer):
        watch = serializer.save(user=self.request.user)
        self._schedule(watch)

    def perform_update(self, serializer):
        watch = serializer.save()
        if "params" in serializer.validated_data or serializer.validated_data.get("active"):
            self._schedule(watch)

    def _schedule(self, watch):
        watch.next_check_at = initial_next_check(watch)
        if watch.next_check_at is None:
            watch.active = False
            watch.message = "That time has already passed."
        elif watch.kind == Watch.Kind.RELEASE:
            watch.message = "Next alert: " + timezone.localtime(watch.next_check_at).strftime("%a %d %b, %H:%M")
        elif watch.kind == Watch.Kind.RAIL:
            watch.message = "Reminder set for when Advance fares usually open."
        else:
            watch.message = "First price check is queued." if flights.available() else \
                "Saved. Add a DUFFEL_ACCESS_TOKEN on the server to start price checks."
        watch.save()

    @action(detail=True, methods=["post"])
    def check(self, request, pk=None):
        """Run a flight check right now (release/rail alerts fire at their time)."""
        watch = self.get_object()
        if watch.kind != Watch.Kind.FLIGHT:
            return Response({"detail": "Only flight watches can be checked on demand."}, status=400)
        return Response(WatchSerializer(run_watch(watch)).data)


@api_view(["GET"])
def travel_status(request):
    return Response({"flights": flights.available(), "rail_fares": fares_loaded()})


@api_view(["POST"])
def rail_split(request):
    stations = request.data.get("stations") or []
    if isinstance(stations, str):
        stations = stations.split(",")
    if len([s for s in stations if s.strip()]) < 2:
        return Response({"detail": "List at least the start and end stations (CRS codes, in calling order)."}, status=400)
    if not fares_loaded():
        return Response({"detail": "No UK fares imported yet. See README → UK rail fares."}, status=400)
    result = cheapest_split(stations, fare_lookup(request.data.get("railcard", "")))
    if not result:
        return Response({"detail": "No fares found for those stations."}, status=404)
    return Response(result)


@api_view(["POST"])
def rail_release(request):
    from datetime import date
    try:
        travel = date.fromisoformat(request.data.get("travel_date", ""))
    except ValueError:
        return Response({"detail": "Use a date like 2027-03-15."}, status=400)
    return Response({"release_date": rail_release_date(travel, int(request.data.get("weeks_ahead") or 12)).isoformat()})
