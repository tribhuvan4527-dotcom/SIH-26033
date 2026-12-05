"""Business logic: price assistant, demand assistant, route planner, gamification."""
from collections import defaultdict
from datetime import timedelta
from math import asin, cos, radians, sin, sqrt
from statistics import median

from django.utils import timezone

from .models import Listing, Order, Profile

GRADE_FACTOR = {"A": 1.05, "B": 1.00, "C": 0.95}
POINTS = {"listing": 10, "order": 10, "unlock_buyer": 15, "unlock_farmer": 20}


def award(user, points):
    profile, _ = Profile.objects.get_or_create(user=user)
    profile.points += points
    profile.save(update_fields=["points"])


def haversine(a, b):
    """Great-circle distance in km between (lat, lon) pairs."""
    lat1, lon1, lat2, lon2 = map(radians, (*a, *b))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * asin(sqrt(h))


def suggest_price(crop, grade="B"):
    """Suggested INR/kg range from the 25th-75th percentile of existing listings, adjusted for grade."""
    prices = sorted(float(p) for p in Listing.objects.filter(crop__iexact=crop).values_list("price_per_kg", flat=True))
    if len(prices) < 3:
        return None
    f = GRADE_FACTOR.get(grade, 1.0)
    n = len(prices)
    return {
        "low": round(prices[int(0.25 * (n - 1))] * f, 2),
        "mid": round(median(prices) * f, 2),
        "high": round(prices[int(0.75 * (n - 1))] * f, 2),
        "factors": [f"{n} existing listings of {crop}", "Range = 25th-75th percentile",
                    f"Grade {grade} adjustment x{f}"],
    }


def forecast_demand(crop, today=None):
    """Damped-trend forecast of next week's demand (kg) from the last 14 days of orders."""
    today = today or timezone.localdate()
    start = today - timedelta(days=13)
    daily = defaultdict(int)
    for o in Order.objects.filter(listing__crop__iexact=crop, created__date__gte=start):
        daily[timezone.localtime(o.created).date()] += o.quantity_kg
    series = [daily[start + timedelta(days=i)] for i in range(14)]
    prev, last = sum(series[:7]), sum(series[7:])
    if prev + last == 0:
        return None
    return {"last_week_kg": last, "prev_week_kg": prev,
            "next_week_kg": max(0, round(last + 0.5 * (last - prev))),
            "trend_pct": round((last - prev) / prev * 100) if prev else None}


def plan_routes(listing, capacity_kg=500):
    """Nearest-neighbour delivery plan: group a listing's orders into vehicle trips from the pickup point."""
    depot = (listing.lat, listing.lon)
    pending = list(listing.orders.select_related("buyer"))
    trips, total_km = [], 0.0
    while pending:
        pos, load, stops, km = depot, 0, [], 0.0
        while pending:
            fits = [o for o in pending if load + o.quantity_kg <= capacity_kg]
            if not fits:
                if stops:
                    break
                fits = pending  # oversized order gets its own trip
            nxt = min(fits, key=lambda o: haversine(pos, (o.drop_lat, o.drop_lon)))
            leg = haversine(pos, (nxt.drop_lat, nxt.drop_lon))
            stops.append({"buyer": nxt.buyer.username, "qty": nxt.quantity_kg, "area": nxt.drop_area,
                          "lat": nxt.drop_lat, "lon": nxt.drop_lon, "leg_km": round(leg, 1)})
            km += leg
            load += nxt.quantity_kg
            pos = (nxt.drop_lat, nxt.drop_lon)
            pending.remove(nxt)
        km += haversine(pos, depot)
        trips.append({"stops": stops, "load_kg": load, "km": round(km, 1)})
        total_km += km
    naive = sum(2 * haversine(depot, (o.drop_lat, o.drop_lon)) for o in listing.orders.all())
    return {"depot": [listing.lat, listing.lon], "trips": trips, "total_km": round(total_km, 1),
            "naive_km": round(naive, 1), "saved_km": round(max(0, naive - total_km), 1)}
