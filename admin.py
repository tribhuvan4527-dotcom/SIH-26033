from django.contrib import admin

from .models import Listing, Order, Profile

admin.site.register([Listing, Order, Profile])
