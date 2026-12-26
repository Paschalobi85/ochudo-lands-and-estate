from django.contrib import admin

from .models import LandListing, ListingMedia, SiteSettings


class ListingMediaInline(admin.TabularInline):
    model = ListingMedia
    extra = 0


@admin.register(LandListing)
class LandListingAdmin(admin.ModelAdmin):
    list_display = ("name", "location", "price", "available", "updated_at")
    list_filter = ("available",)
    search_fields = ("name", "location", "description")
    inlines = (ListingMediaInline,)


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ("whatsapp_number", "updated_at")

