from django.conf import settings
from django.db import models
from django.db.models import Sum

GRADES = [("A", "Grade A"), ("B", "Grade B"), ("C", "Grade C")]
GROUP_DISCOUNT = 0.05  # 5% off once the group target is reached
BADGES = [(400, "Agri Champion"), (150, "Harvester"), (50, "Sprout"), (0, "Seedling")]


def badge_for_points(points):
    return next(name for threshold, name in BADGES if points >= threshold)


class Profile(models.Model):
    """Gamification state: points earned by farmers and buyers."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    points = models.PositiveIntegerField(default=0)

    @property
    def badge(self):
        return badge_for_points(self.points)

    def __str__(self):
        return f"{self.user} ({self.points} pts)"


class Listing(models.Model):
    farmer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="listings")
    crop = models.CharField(max_length=100)
    quantity_kg = models.PositiveIntegerField()
    grade = models.CharField(max_length=1, choices=GRADES, default="B")
    price_per_kg = models.DecimalField(max_digits=8, decimal_places=2)
    area = models.CharField("Pickup area", max_length=120)
    lat = models.FloatField("Pickup latitude")
    lon = models.FloatField("Pickup longitude")
    group_target_kg = models.PositiveIntegerField(default=100)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created"]

    @property
    def ordered_kg(self):
        return self.orders.aggregate(t=Sum("quantity_kg"))["t"] or 0

    @property
    def remaining_kg(self):
        return max(0, self.quantity_kg - self.ordered_kg)

    @property
    def group_unlocked(self):
        return self.ordered_kg >= self.group_target_kg

    @property
    def progress_pct(self):
        return min(100, int(self.ordered_kg * 100 / max(1, self.group_target_kg)))

    @property
    def current_price(self):
        factor = 1 - GROUP_DISCOUNT if self.group_unlocked else 1
        return round(float(self.price_per_kg) * factor, 2)

    @property
    def farmer_badge(self):
        p = Profile.objects.filter(user=self.farmer).first()
        return p.badge if p else "Seedling"

    def __str__(self):
        return f"{self.crop} ({self.quantity_kg} kg) by {self.farmer}"


class Order(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="orders")
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="orders")
    quantity_kg = models.PositiveIntegerField()
    drop_area = models.CharField("Delivery area", max_length=120)
    drop_lat = models.FloatField("Delivery latitude")
    drop_lon = models.FloatField("Delivery longitude")
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.buyer}: {self.quantity_kg} kg of {self.listing.crop}"
