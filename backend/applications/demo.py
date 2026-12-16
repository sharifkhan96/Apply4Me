"""A demo event so people (and tests) can try Apply4Me without touching a real event."""
import json
from datetime import timedelta

from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from .models import DemoRegistration


def _event():
    start = (timezone.now() + timedelta(days=21)).replace(hour=18, minute=0, second=0, microsecond=0)
    return {
        "title": "Founders & Builders Night — Berlin",
        "start": start, "end": start + timedelta(hours=3),
        "location": "Factory Görlitzer Park, Lobeckstraße 30-35, Berlin",
        "image": "https://images.unsplash.com/photo-1540575467063-178a50c2df87?w=1200&q=80",
        "description": "An evening of lightning talks, demos and good conversations with founders, "
                       "engineers and students. Free, but spots are limited: apply below.",
    }


def _jsonld(event):
    return json.dumps({
        "@context": "https://schema.org", "@type": "Event", "name": event["title"],
        "startDate": event["start"].isoformat(), "endDate": event["end"].isoformat(),
        "location": {"@type": "Place", "name": "Factory Görlitzer Park",
                     "address": {"@type": "PostalAddress", "streetAddress": "Lobeckstraße 30-35",
                                 "addressLocality": "Berlin", "addressCountry": "DE"}},
        "image": event["image"], "description": event["description"],
    })


@csrf_exempt
def demo_event(request):
    event = _event()
    if request.method == "POST":
        data = {k: (v if len(v) > 1 else v[0]) for k, v in request.POST.lists()}
        cv = request.FILES.get("resume")
        missing = [f for f in ("first_name", "last_name", "email", "status", "agree_coc") if not data.get(f)]
        if missing:
            return render(request, "demo/event.html", {"event": event, "jsonld": _jsonld(event),
                                                       "errors": missing, "data": data}, status=400)
        DemoRegistration.objects.create(data=data, cv_name=cv.name if cv else "")
        return render(request, "demo/thanks.html", {"event": event, "name": data.get("first_name")})
    return render(request, "demo/event.html", {"event": event, "jsonld": _jsonld(event)})


def demo_event_js(request):
    """Same event, but the form only exists after JavaScript runs (like Luma, Tally, MS Forms)."""
    event = _event()
    return render(request, "demo/event_js.html", {"event": event, "jsonld": _jsonld(event)})
