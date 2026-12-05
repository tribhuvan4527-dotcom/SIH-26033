import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from market.models import Listing, Order
from market.services import award

User = get_user_model()
PLACES = {  # Chennai-area demo coordinates
    "Pallavaram": (12.9675, 80.1491), "Tambaram": (12.9249, 80.1000), "Chromepet": (12.9516, 80.1462),
    "Velachery": (12.9815, 80.2180), "Adyar": (13.0012, 80.2565), "T Nagar": (13.0418, 80.2341),
}


def user(name):
    u, _ = User.objects.get_or_create(username=name)
    u.set_password("demo1234")
    u.save()
    return u


class Command(BaseCommand):
    help = "Create demo farmers, buyers, listings and back-dated orders (password: demo1234)"

    def handle(self, *args, **opts):
        if Listing.objects.exists():
            self.stdout.write("Demo data already present.")
            return
        random.seed(1)
        farmers = [user(n) for n in ("ravi", "meena", "kumar")]
        buyers = [user(n) for n in ("anita", "sea_hotel", "fresh_mart")]
        area, (lat, lon) = "Pallavaram", PLACES["Pallavaram"]
        specs = [("Tomato", 22), ("Tomato", 24), ("Tomato", 26), ("Tomato", 28), ("Onion", 30), ("Brinjal", 35)]
        listings = []
        for i, (crop, price) in enumerate(specs):
            l = Listing.objects.create(farmer=farmers[i % 3], crop=crop, quantity_kg=800, grade="AB"[i % 2],
                                       price_per_kg=price, area=area, lat=lat, lon=lon, group_target_kg=100)
            award(l.farmer, 10)
            listings.append(l)
        places = [p for p in PLACES if p != "Pallavaram"]
        for day in range(13, -1, -1):
            for _ in range(random.randint(1, 3)):
                name = random.choice(places)
                o = Order.objects.create(listing=listings[0], buyer=random.choice(buyers),
                                         quantity_kg=random.randint(10, 40), drop_area=name,
                                         drop_lat=PLACES[name][0], drop_lon=PLACES[name][1])
                Order.objects.filter(pk=o.pk).update(created=timezone.now() - timedelta(days=day))
                award(o.buyer, 10)
        self.stdout.write(self.style.SUCCESS("Demo data created. Log in as ravi / anita (password demo1234)."))
