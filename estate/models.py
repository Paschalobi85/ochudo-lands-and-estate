from pathlib import Path
import uuid

from django.core.validators import RegexValidator
from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver

from .storage import listing_media_storage


def land_media_path(instance, filename):
    extension = Path(filename).suffix.lower()
    return f"listings/{instance.listing_id}/{uuid.uuid4().hex}{extension}"


class LandListing(models.Model):
    name = models.CharField(max_length=100)
    location = models.CharField(max_length=120)
    size = models.CharField(max_length=50)
    price = models.CharField(max_length=60)
    description = models.CharField(max_length=1000)
    available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return self.name


class ListingMedia(models.Model):
    listing = models.ForeignKey(
        LandListing,
        related_name="media",
        on_delete=models.CASCADE,
    )
    file = models.FileField(upload_to=land_media_path)
    media_type = models.CharField(max_length=32)
    original_name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.original_name


@receiver(post_delete, sender=ListingMedia)
def delete_listing_file(sender, instance, **kwargs):
    if instance.file.name:
        listing_media_storage(instance.media_type).delete(instance.file.name)


class SiteSettings(models.Model):
    whatsapp_number = models.CharField(
        max_length=15,
        blank=True,
        validators=[RegexValidator(r"^[0-9]{7,15}$")],
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return "Website settings"
