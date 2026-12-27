import json
import logging
import re
from functools import wraps

from cloudinary.exceptions import Error as CloudinaryError
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from django.views.static import serve
from requests.exceptions import RequestException

from .models import LandListing, ListingMedia, SiteSettings
from .storage import listing_media_storage


logger = logging.getLogger(__name__)
ALLOWED_MEDIA_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/gif",
    "video/mp4",
    "video/webm",
    "video/quicktime",
}
MAX_MEDIA_SIZE = 50 * 1024 * 1024
WHATSAPP_PATTERN = re.compile(r"^[0-9]{7,15}$")


def home(request):
    return render(request, "estate/index.html")


def serve_media(request, path):
    return serve(request, path, document_root=settings.MEDIA_ROOT)


@ensure_csrf_cookie
@login_required(login_url="estate:admin-login")
def admin_dashboard(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Superuser access is required.")
    return render(request, "estate/admin.html")


def superuser_api(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Authentication required."}, status=401)
        if not request.user.is_superuser:
            return JsonResponse({"error": "Superuser access is required."}, status=403)
        return view(request, *args, **kwargs)

    return wrapped


def serialize_media(media):
    storage = listing_media_storage(media.media_type)
    if settings.CLOUDINARY_STORAGE_CONFIGURED:
        cloudinary_prefix = f"{settings.MEDIA_URL.strip('/')}/"
        available = media.file.name.startswith(cloudinary_prefix)
        size = 0
    else:
        try:
            size = storage.size(media.file.name) if media.file.name else None
        except FileNotFoundError:
            size = None
        available = size is not None
    if not available:
        logger.warning(
            "Listing media file is missing (listing=%s, media=%s, name=%s).",
            media.listing_id,
            media.pk,
            media.file.name,
        )
    return {
        "url": storage.url(media.file.name) if available else "",
        "type": media.media_type,
        "name": media.original_name,
        "size": size if available else 0,
        "available": available,
    }


def serialize_listing(listing):
    return {
        "id": listing.pk,
        "name": listing.name,
        "location": listing.location,
        "size": listing.size,
        "price": listing.price,
        "description": listing.description,
        "available": listing.available,
        "createdAt": listing.created_at.isoformat(),
        "media": [serialize_media(media) for media in listing.media.all()],
    }


@require_GET
def public_data(request):
    listings = LandListing.objects.prefetch_related("media").all()
    settings = SiteSettings.objects.first()
    return JsonResponse(
        {
            "listings": [serialize_listing(listing) for listing in listings],
            "whatsappNumber": settings.whatsapp_number if settings else "",
        }
    )


@require_http_methods(["GET", "POST"])
@superuser_api
def admin_listings(request):
    if request.method == "GET":
        listings = LandListing.objects.prefetch_related("media").all()
        settings = SiteSettings.objects.first()
        return JsonResponse(
            {
                "listings": [serialize_listing(listing) for listing in listings],
                "whatsappNumber": settings.whatsapp_number if settings else "",
            }
        )
    return save_listing(request)


def listing_fields(data):
    limits = {
        "name": 100,
        "location": 120,
        "size": 50,
        "price": 60,
        "description": 1000,
    }
    fields = {}
    for key, limit in limits.items():
        value = str(data.get(key, "")).strip()
        if not value:
            return None, f"{key.capitalize()} is required."
        if len(value) > limit:
            return None, f"{key.capitalize()} is too long."
        fields[key] = value
    return fields, None


def validate_media(files):
    for file in files:
        if file.content_type not in ALLOWED_MEDIA_TYPES or file.size > MAX_MEDIA_SIZE:
            return "Use supported image/video files no larger than 50 MB each."
    return None


def save_media_files(listing, files):
    if not files:
        return
    for file in files:
        media = ListingMedia(
            listing=listing,
            media_type=file.content_type,
            original_name=file.name[:255],
        )
        storage = listing_media_storage(media.media_type)
        upload_name = media._meta.get_field("file").generate_filename(media, file.name)
        media.file.name = storage.save(upload_name, file)
        media.save()


def save_listing(request, listing=None):
    fields, error = listing_fields(request.POST)
    if error:
        return JsonResponse({"error": error}, status=400)
    files = request.FILES.getlist("media")
    media_error = validate_media(files)
    if media_error:
        return JsonResponse({"error": media_error}, status=400)
    if files and not settings.DEBUG and not settings.CLOUDINARY_STORAGE_CONFIGURED:
        return JsonResponse(
            {"error": "Configure Cloudinary storage in Render before uploading media."},
            status=503,
        )

    if listing is None:
        listing = LandListing.objects.create(**fields)
    else:
        for key, value in fields.items():
            setattr(listing, key, value)
        listing.save()

    try:
        save_media_files(listing, files)
    except (CloudinaryError, RequestException):
        logger.exception("Could not upload listing media (listing=%s).", listing.pk)
        return JsonResponse(
            {"error": "The video or image could not be uploaded. Check its format and try again."},
            status=502,
        )
    return JsonResponse({"listing": serialize_listing(listing)})


@require_POST
@superuser_api
def admin_listing_detail(request, listing_id):
    listing = get_object_or_404(LandListing, pk=listing_id)
    return save_listing(request, listing)


@require_POST
@superuser_api
def admin_listing_status(request, listing_id):
    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid request body."}, status=400)
    if not isinstance(payload.get("available"), bool):
        return JsonResponse({"error": "Availability must be true or false."}, status=400)
    listing = get_object_or_404(LandListing, pk=listing_id)
    listing.available = payload["available"]
    listing.save(update_fields=("available", "updated_at"))
    return JsonResponse({"listing": serialize_listing(listing)})


@require_http_methods(["DELETE"])
@superuser_api
def admin_listing_delete(request, listing_id):
    listing = get_object_or_404(LandListing, pk=listing_id)
    listing.delete()
    return JsonResponse({"deleted": True})


@require_POST
@superuser_api
def admin_settings(request):
    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid request body."}, status=400)
    number = str(payload.get("whatsappNumber", "")).strip()
    if number and not WHATSAPP_PATTERN.fullmatch(number):
        return JsonResponse({"error": "Enter 7–15 digits, including the country code."}, status=400)
    settings, _ = SiteSettings.objects.get_or_create(pk=1)
    settings.whatsapp_number = number
    settings.save(update_fields=("whatsapp_number", "updated_at"))
    return JsonResponse({"whatsappNumber": settings.whatsapp_number})
