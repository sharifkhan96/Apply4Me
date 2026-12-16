"""Flight prices through Duffel (https://duffel.com/docs). A free test token works with the
"Duffel Airways" sandbox; a live token returns real airline fares."""
import itertools
import logging
from datetime import date, timedelta
from decimal import Decimal
from urllib.parse import quote

import requests
from django.conf import settings

log = logging.getLogger(__name__)
API = "https://api.duffel.com/air/offer_requests"
MAX_SEARCHES = 12  # per check: dates x origins x destinations


class FlightProviderError(Exception):
    pass


def available() -> bool:
    return bool(settings.DUFFEL_ACCESS_TOKEN)


def search_once(origin, destination, depart: date, return_date: date | None, adults=1, cabin="economy",
                max_connections=1) -> list[dict]:
    slices = [{"origin": origin, "destination": destination, "departure_date": depart.isoformat()}]
    if return_date:
        slices.append({"origin": destination, "destination": origin, "departure_date": return_date.isoformat()})
    body = {"data": {"slices": slices, "passengers": [{"type": "adult"}] * max(1, int(adults)),
                     "cabin_class": cabin, "max_connections": max_connections}}
    response = requests.post(API, params={"return_offers": "true", "supplier_timeout": 15000}, json=body, timeout=45,
                             headers={"Authorization": f"Bearer {settings.DUFFEL_ACCESS_TOKEN}",
                                      "Duffel-Version": "v2", "Accept": "application/json"})
    if response.status_code >= 400:
        try:
            detail = response.json()["errors"][0]["message"]
        except (ValueError, KeyError, IndexError):
            detail = f"HTTP {response.status_code}"
        raise FlightProviderError(detail)
    offers = []
    for offer in response.json().get("data", {}).get("offers", []):
        segments = [s for sl in offer.get("slices", []) for s in sl.get("segments", [])]
        offers.append({
            "price": Decimal(offer["total_amount"]), "currency": offer["total_currency"],
            "airline": (offer.get("owner") or {}).get("name", ""),
            "origin": origin, "destination": destination, "depart": depart.isoformat(),
            "return": return_date.isoformat() if return_date else None,
            "stops": max(len(sl.get("segments", [])) - 1 for sl in offer.get("slices", [{}])) if offer.get("slices") else 0,
            "departs_at": segments[0].get("departing_at") if segments else None,
        })
    return offers


def search_window(params: dict) -> tuple[dict | None, list[str]]:
    """Cheapest offer across flexible dates and nearby airports. Returns (offer, errors)."""
    origins = [o.strip().upper() for o in params.get("origins", []) if o.strip()]
    destinations = [d.strip().upper() for d in params.get("destinations", []) if d.strip()]
    depart = date.fromisoformat(params["depart_date"])
    ret = date.fromisoformat(params["return_date"]) if params.get("return_date") else None
    flex = min(int(params.get("flex_days") or 0), 3)
    shifts = sorted(range(-flex, flex + 1), key=abs)
    combos = list(itertools.product(shifts, origins, destinations))[:MAX_SEARCHES]
    best, errors = None, []
    for shift, origin, destination in combos:
        d = depart + timedelta(days=shift)
        if d < date.today():
            continue
        r = ret + timedelta(days=shift) if ret else None
        try:
            offers = search_once(origin, destination, d, r, params.get("adults", 1), params.get("cabin", "economy"))
        except (FlightProviderError, requests.RequestException) as exc:
            errors.append(f"{origin}→{destination} {d}: {exc}")
            continue
        for offer in offers:
            if best is None or offer["price"] < best["price"]:
                best = offer
    return best, errors


def google_flights_link(offer: dict) -> str:
    q = f"Flights from {offer['origin']} to {offer['destination']} on {offer['depart']}"
    if offer.get("return"):
        q += f" returning {offer['return']}"
    return "https://www.google.com/travel/flights?q=" + quote(q)
