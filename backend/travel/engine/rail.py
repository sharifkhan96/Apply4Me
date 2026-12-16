"""UK rail: split-ticket search over imported fares.

Splitting a journey (A→B + B→C instead of A→C) is legal in Great Britain as long as the train
calls at the split station. Given the stations a train calls at, find the cheapest set of tickets.
"""
from decimal import Decimal

from ..models import RailFare


def fare_lookup(railcard: str = ""):
    """Return f(origin, destination) -> (price, ticket_type) | None using the imported fares table."""
    cache = {}

    def lookup(a, b):
        key = (a, b)
        if key not in cache:
            qs = RailFare.objects.filter(origin__in=[a, b], destination__in=[a, b]).exclude(origin=b, destination=b)
            qs = qs.filter(railcard__in=["", railcard]) if railcard else qs.filter(railcard="")
            row = qs.filter(origin=a, destination=b).order_by("price").first() or \
                qs.filter(origin=b, destination=a).order_by("price").first()
            cache[key] = (row.price, row.ticket_type) if row else None
        return cache[key]

    return lookup


def cheapest_split(stations: list[str], fare) -> dict | None:
    """Dynamic programming over the calling points: best[i] = cheapest way to reach stations[i]."""
    stations = [s.strip().upper() for s in stations if s.strip()]
    n = len(stations)
    if n < 2:
        return None
    best = [None] * n
    best[0] = (Decimal("0"), [])
    for j in range(1, n):
        for i in range(j):
            if best[i] is None:
                continue
            leg = fare(stations[i], stations[j])
            if leg is None:
                continue
            total = best[i][0] + leg[0]
            if best[j] is None or total < best[j][0]:
                best[j] = (total, best[i][1] + [{"from": stations[i], "to": stations[j],
                                                  "price": str(leg[0]), "ticket": leg[1]}])
    if best[-1] is None:
        return None
    through = fare(stations[0], stations[-1])
    total = best[-1][0]
    return {
        "total": str(total), "legs": best[-1][1],
        "through_price": str(through[0]) if through else None,
        "saving": str(through[0] - total) if through and through[0] > total else "0.00",
        "is_split": len(best[-1][1]) > 1,
    }


def fares_loaded() -> int:
    return RailFare.objects.count()
