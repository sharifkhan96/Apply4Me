from datetime import date, datetime

from rest_framework import serializers

from .models import Watch

IATA = r"^[A-Za-z]{3}$"


def _codes(value, name):
    codes = [c.strip().upper() for c in (value if isinstance(value, list) else str(value).split(",")) if c.strip()]
    if not codes or any(len(c) != 3 or not c.isalpha() for c in codes):
        raise serializers.ValidationError({name: "Use 3-letter codes, e.g. LHR, LGW."})
    return codes[:4]


def _future_date(value, name):
    try:
        d = date.fromisoformat(str(value))
    except ValueError:
        raise serializers.ValidationError({name: "Use a date like 2027-03-15."})
    if d < date.today():
        raise serializers.ValidationError({name: "That date has passed."})
    return d.isoformat()


class WatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Watch
        exclude = ["user"]
        read_only_fields = ["next_check_at", "last_checked_at", "best_price", "currency", "best_offer", "history",
                            "last_notified_price", "last_notified_at", "message", "created_at", "updated_at"]

    def validate(self, attrs):
        kind = attrs.get("kind") or getattr(self.instance, "kind", None)
        p = dict(attrs.get("params") or getattr(self.instance, "params", {}) or {})
        if kind == Watch.Kind.RELEASE:
            repeat = p.get("repeat") or "none"
            if repeat not in ("none", "monthly", "weekly"):
                raise serializers.ValidationError({"params": "repeat must be none, monthly or weekly."})
            if repeat == "none":
                try:
                    datetime.fromisoformat(str(p.get("at")))
                except ValueError:
                    raise serializers.ValidationError({"params": "Pick a date and time."})
            else:
                days = [int(d) for d in p.get("days") or []]
                limit = range(1, 32) if repeat == "monthly" else range(0, 7)
                if not days or any(d not in limit for d in days):
                    raise serializers.ValidationError({"params": "Pick at least one valid day."})
                p["days"] = days
                if not str(p.get("time", "")).count(":"):
                    raise serializers.ValidationError({"params": "Pick a time like 11:00."})
        elif kind == Watch.Kind.FLIGHT:
            p["origins"] = _codes(p.get("origins"), "origins")
            p["destinations"] = _codes(p.get("destinations"), "destinations")
            p["depart_date"] = _future_date(p.get("depart_date"), "depart_date")
            if p.get("return_date"):
                p["return_date"] = _future_date(p["return_date"], "return_date")
                if p["return_date"] < p["depart_date"]:
                    raise serializers.ValidationError({"return_date": "Return must be after departure."})
            p["flex_days"] = max(0, min(int(p.get("flex_days") or 0), 3))
            p["adults"] = max(1, min(int(p.get("adults") or 1), 9))
            p["cabin"] = p.get("cabin") if p.get("cabin") in ("economy", "premium_economy", "business", "first") else "economy"
            p["check_every_hours"] = max(1, min(int(p.get("check_every_hours") or 6), 48))
            if p.get("max_price") not in (None, ""):
                p["max_price"] = float(p["max_price"])
        elif kind == Watch.Kind.RAIL:
            p["origin"] = (p.get("origin") or "").strip()
            p["destination"] = (p.get("destination") or "").strip()
            if not p["origin"] or not p["destination"]:
                raise serializers.ValidationError({"params": "Add where from and where to."})
            p["travel_date"] = _future_date(p.get("travel_date"), "travel_date")
            p["weeks_ahead"] = max(1, min(int(p.get("weeks_ahead") or 12), 52))
            stations = p.get("stations") or []
            if isinstance(stations, str):
                stations = stations.split(",")
            p["stations"] = [s.strip().upper() for s in stations if s.strip()][:30]
        attrs["params"] = p
        return attrs
