from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("signup/", views.signup, name="signup"),
    path("listing/new/", views.listing_new, name="listing_new"),
    path("listing/<int:pk>/", views.detail, name="detail"),
    path("listing/<int:pk>/routes/", views.routes, name="routes"),
    path("leaderboard/", views.leaderboard, name="leaderboard"),
    path("api/price/", views.price_api, name="price_api"),
]
