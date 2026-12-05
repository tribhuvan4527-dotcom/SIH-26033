from django import forms

from .models import Listing, Order


class ListingForm(forms.ModelForm):
    class Meta:
        model = Listing
        fields = ["crop", "quantity_kg", "grade", "price_per_kg", "area", "lat", "lon", "group_target_kg"]


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["quantity_kg", "drop_area", "drop_lat", "drop_lon"]

    def __init__(self, *args, listing=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.listing = listing

    def clean_quantity_kg(self):
        q = self.cleaned_data["quantity_kg"]
        if q < 1 or q > self.listing.remaining_kg:
            raise forms.ValidationError(f"Enter a quantity between 1 and {self.listing.remaining_kg} kg.")
        return q
