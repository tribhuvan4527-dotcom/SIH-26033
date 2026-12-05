from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from . import services
from .forms import ListingForm, OrderForm
from .models import Listing, Profile


def home(request):
    q = request.GET.get("q", "").strip()
    listings = Listing.objects.select_related("farmer")
    if q:
        listings = listings.filter(crop__icontains=q)
    return render(request, "market/home.html", {"listings": listings, "q": q})


def signup(request):
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("home")
    return render(request, "registration/signup.html", {"form": form})


@login_required
def listing_new(request):
    form = ListingForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        listing = form.save(commit=False)
        listing.farmer = request.user
        listing.save()
        services.award(request.user, services.POINTS["listing"])
        messages.success(request, f"Listing created. +{services.POINTS['listing']} points!")
        return redirect("detail", pk=listing.pk)
    return render(request, "market/listing_form.html", {"form": form})


def detail(request, pk):
    listing = get_object_or_404(Listing, pk=pk)
    form = OrderForm(request.POST or None, listing=listing)
    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect("login")
        if form.is_valid():
            was_unlocked = listing.group_unlocked
            order = form.save(commit=False)
            order.listing, order.buyer = listing, request.user
            order.save()
            services.award(request.user, services.POINTS["order"])
            if not was_unlocked and listing.group_unlocked:
                services.award(request.user, services.POINTS["unlock_buyer"])
                services.award(listing.farmer, services.POINTS["unlock_farmer"])
                messages.success(request, "Group target reached - everyone now gets 5% off!")
            else:
                messages.success(request, "Order placed.")
            return redirect("detail", pk=pk)
    return render(request, "market/detail.html", {
        "listing": listing, "form": form,
        "price": services.suggest_price(listing.crop, listing.grade),
        "demand": services.forecast_demand(listing.crop),
    })


@login_required
def routes(request, pk):
    listing = get_object_or_404(Listing, pk=pk)
    if listing.farmer != request.user:
        raise PermissionDenied
    plan = services.plan_routes(listing)
    return render(request, "market/routes.html", {"listing": listing, "plan": plan})


def leaderboard(request):
    return render(request, "market/leaderboard.html",
                  {"profiles": Profile.objects.select_related("user").order_by("-points")[:10]})


def price_api(request):
    crop, grade = request.GET.get("crop", ""), request.GET.get("grade", "B")
    return JsonResponse({"suggestion": services.suggest_price(crop, grade) if crop else None})
