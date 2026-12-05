from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from . import services
from .models import Listing, Order, Profile

User = get_user_model()


class MarketTests(TestCase):
    def setUp(self):
        self.farmer = User.objects.create_user("farmer", password="x")
        self.buyer = User.objects.create_user("buyer", password="x")
        self.listing = Listing.objects.create(farmer=self.farmer, crop="Tomato", quantity_kg=500, grade="B",
                                              price_per_kg=20, area="Pallavaram", lat=12.9675, lon=80.1491,
                                              group_target_kg=100)

    def order(self, qty, lat=12.99, lon=80.20, name="x"):
        return Order.objects.create(listing=self.listing, buyer=self.buyer, quantity_kg=qty,
                                    drop_area=name, drop_lat=lat, drop_lon=lon)

    def test_group_discount_and_points(self):
        self.client.force_login(self.buyer)
        data = {"quantity_kg": 100, "drop_area": "Adyar", "drop_lat": 13.0, "drop_lon": 80.25}
        self.assertEqual(self.client.post(reverse("detail", args=[self.listing.pk]), data).status_code, 302)
        self.assertTrue(self.listing.group_unlocked)
        self.assertEqual(self.listing.current_price, 19.0)
        self.assertEqual(Profile.objects.get(user=self.buyer).points, 25)
        self.assertEqual(Profile.objects.get(user=self.farmer).points, 20)

    def test_cannot_overorder(self):
        self.client.force_login(self.buyer)
        data = {"quantity_kg": 9999, "drop_area": "Adyar", "drop_lat": 13.0, "drop_lon": 80.25}
        self.client.post(reverse("detail", args=[self.listing.pk]), data)
        self.assertEqual(Order.objects.count(), 0)

    def test_price_suggestion(self):
        for p in (22, 24, 26):
            Listing.objects.create(farmer=self.farmer, crop="Tomato", quantity_kg=10, price_per_kg=p,
                                   area="a", lat=0, lon=0)
        s = services.suggest_price("tomato", "B")
        self.assertIsNotNone(s)
        self.assertLessEqual(s["low"], s["mid"])
        self.assertLessEqual(s["mid"], s["high"])
        self.assertIsNone(services.suggest_price("Mango"))

    def test_route_grouping_respects_capacity_and_saves_km(self):
        for i in range(4):
            self.order(200, lat=12.99 + i * 0.001)
        plan = services.plan_routes(self.listing, capacity_kg=500)
        self.assertEqual(len(plan["trips"]), 2)
        self.assertTrue(all(t["load_kg"] <= 500 for t in plan["trips"]))
        self.assertGreaterEqual(plan["saved_km"], 0)

    def test_forecast(self):
        o = self.order(50)
        Order.objects.filter(pk=o.pk).update(created=timezone.now() - timedelta(days=2))
        f = services.forecast_demand("Tomato")
        self.assertEqual(f["last_week_kg"], 50)
        self.assertIsNone(services.forecast_demand("Mango"))

    def test_pages_render(self):
        self.order(30)
        self.client.force_login(self.farmer)
        for name, args in [("home", []), ("detail", [self.listing.pk]), ("routes", [self.listing.pk]),
                           ("leaderboard", []), ("listing_new", []), ("login", []), ("signup", [])]:
            self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 200, name)
        self.client.force_login(self.buyer)
        self.assertEqual(self.client.get(reverse("routes", args=[self.listing.pk])).status_code, 403)
