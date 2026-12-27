import json
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile

from .models import LandListing, ListingMedia, SiteSettings


class AdminAccessTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.email = "admin@example.com"
        self.password = "Testing-password-43!"
        self.admin = user_model.objects.create_superuser(
            username=self.email,
            email=self.email,
            password=self.password,
        )
        self.regular_user = user_model.objects.create_user(
            username="visitor",
            password=self.password,
        )

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("estate:admin-dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("next=/admin4111/", response["Location"])

    def test_superuser_dashboard_and_public_home_render(self):
        response = self.client.get(reverse("estate:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "ochudolandandestates@gmail.com")
        self.assertContains(response, "No 09 Okotomi Road.")
        self.client.force_login(self.admin)
        response = self.client.get(reverse("estate:admin-dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.email)

    def test_admin_api_denies_anonymous_and_non_superuser(self):
        url = reverse("estate:admin-listings")
        self.assertEqual(self.client.get(url).status_code, 401)
        settings_url = reverse("estate:admin-settings")
        self.assertEqual(
            self.client.post(
                settings_url,
                data=json.dumps({"whatsappNumber": "15551234567"}),
                content_type="application/json",
            ).status_code,
            401,
        )
        self.client.force_login(self.regular_user)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(
            self.client.post(
                settings_url,
                data=json.dumps({"whatsappNumber": "15551234567"}),
                content_type="application/json",
            ).status_code,
            403,
        )

    def test_superuser_can_set_and_change_whatsapp_number(self):
        self.client.force_login(self.admin)
        settings_url = reverse("estate:admin-settings")
        for number in ("15551234567", "15557654321"):
            response = self.client.post(
                settings_url,
                data=json.dumps({"whatsappNumber": number}),
                content_type="application/json",
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["whatsappNumber"], number)

        self.assertEqual(SiteSettings.objects.get(pk=1).whatsapp_number, "15557654321")
        public_data = self.client.get(reverse("estate:public-data")).json()
        self.assertEqual(public_data["whatsappNumber"], "15557654321")

        response = self.client.post(
            settings_url,
            data=json.dumps({"whatsappNumber": ""}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(SiteSettings.objects.get(pk=1).whatsapp_number, "")

    def test_deployment_superuser_is_created_once_without_password_reset(self):
        email = "deployment-admin@example.com"
        user_model = get_user_model()
        env = {
            "DJANGO_SUPERUSER_EMAIL": email,
            "DJANGO_SUPERUSER_PASSWORD": "Initial-password-42!",
        }
        with patch.dict("os.environ", env):
            call_command("ensure_admin")
        user = user_model.objects.get(username=email)
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.check_password("Initial-password-42!"))

        env["DJANGO_SUPERUSER_PASSWORD"] = "Changed-password-43!"
        with patch.dict("os.environ", env):
            call_command("ensure_admin")
        user.refresh_from_db()
        self.assertTrue(user.check_password("Initial-password-42!"))

    def test_public_data_starts_with_updated_whatsapp_number(self):
        response = self.client.get(reverse("estate:public-data"))
        self.assertEqual(response.json()["whatsappNumber"], "2347045866425")

    @override_settings(CORS_ALLOWED_ORIGINS=["https://ochudo-lands.netlify.app"])
    def test_public_data_allows_configured_netlify_origin(self):
        response = self.client.get(
            reverse("estate:public-data"),
            HTTP_ORIGIN="https://ochudo-lands.netlify.app",
        )
        self.assertEqual(
            response["Access-Control-Allow-Origin"],
            "https://ochudo-lands.netlify.app",
        )

    def test_superuser_can_create_update_status_and_delete_listing(self):
        self.client.force_login(self.admin)
        collection_url = reverse("estate:admin-listings")
        response = self.client.post(collection_url, {
            "name": "Test parcel",
            "location": "Accra",
            "size": "500 sqm",
            "price": "GHS 50,000",
            "description": "Near the main road.",
        })
        self.assertEqual(response.status_code, 200)
        listing_id = response.json()["listing"]["id"]
        listing = LandListing.objects.get(pk=listing_id)

        response = self.client.post(
            reverse("estate:admin-listing-status", args=[listing_id]),
            data=json.dumps({"available": False}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        listing.refresh_from_db()
        self.assertFalse(listing.available)

        response = self.client.post(
            reverse("estate:admin-listing-detail", args=[listing_id]),
            {
                "name": "Updated parcel",
                "location": "Kumasi",
                "size": "600 sqm",
                "price": "GHS 60,000",
                "description": "Updated location details.",
            },
        )
        self.assertEqual(response.status_code, 200)
        listing.refresh_from_db()
        self.assertEqual(listing.name, "Updated parcel")
        self.assertFalse(listing.available)

        response = self.client.get(reverse("estate:public-data"))
        self.assertEqual(response.json()["listings"][0]["location"], "Kumasi")
        self.assertEqual(
            self.client.delete(reverse("estate:admin-listing-delete", args=[listing_id])).status_code,
            200,
        )
        self.assertFalse(LandListing.objects.filter(pk=listing_id).exists())

    def test_uploaded_media_is_removed_with_listing(self):
        with TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root, DEBUG=True):
                self.client.force_login(self.admin)
                response = self.client.post(reverse("estate:admin-listings"), {
                    "name": "Media parcel",
                    "location": "Accra",
                    "size": "500 sqm",
                    "price": "Contact us",
                    "description": "Land with photos.",
                    "media": SimpleUploadedFile(
                        "plot.png",
                        b"test-image-content",
                        content_type="image/png",
                    ),
                })
                self.assertEqual(response.status_code, 200)
                listing_id = response.json()["listing"]["id"]
                self.assertEqual(ListingMedia.objects.filter(listing_id=listing_id).count(), 1)
                media_url = response.json()["listing"]["media"][0]["url"]
                with override_settings(DEBUG=False):
                    media_response = self.client.get(media_url)
                self.assertEqual(media_response.status_code, 200)
                self.assertEqual(
                    b"".join(media_response.streaming_content),
                    b"test-image-content",
                )
                self.assertEqual(
                    self.client.delete(
                        reverse("estate:admin-listing-delete", args=[listing_id])
                    ).status_code,
                    200,
                )
                self.assertFalse(ListingMedia.objects.filter(listing_id=listing_id).exists())

    def test_missing_uploaded_media_does_not_break_public_data(self):
        with TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                listing = LandListing.objects.create(
                    name="Media parcel",
                    location="Accra",
                    size="500 sqm",
                    price="Contact us",
                    description="Land with missing photos.",
                )
                ListingMedia.objects.create(
                    listing=listing,
                    file="listings/missing/plot.png",
                    media_type="image/png",
                    original_name="plot.png",
                )

                response = self.client.get(reverse("estate:public-data"))

        self.assertEqual(response.status_code, 200)
        media = response.json()["listings"][0]["media"][0]
        self.assertFalse(media["available"])
        self.assertEqual(media["url"], "")
        self.assertEqual(media["size"], 0)

    def test_production_media_upload_requires_cloudinary_configuration(self):
        self.client.force_login(self.admin)
        with override_settings(DEBUG=False, CLOUDINARY_STORAGE_CONFIGURED=False):
            response = self.client.post(reverse("estate:admin-listings"), {
                "name": "Media parcel",
                "location": "Accra",
                "size": "500 sqm",
                "price": "Contact us",
                "description": "Land with photos.",
                "media": SimpleUploadedFile(
                    "plot.png",
                    b"test-image-content",
                    content_type="image/png",
                ),
            })

        self.assertEqual(response.status_code, 503)
        self.assertIn("Configure Cloudinary", response.json()["error"])
        self.assertFalse(LandListing.objects.exists())

    def test_cloudinary_upload_error_returns_json_instead_of_server_error(self):
        from cloudinary.exceptions import Error as CloudinaryError

        self.client.force_login(self.admin)
        with (
            override_settings(DEBUG=False, CLOUDINARY_STORAGE_CONFIGURED=True),
            patch(
                "estate.views.save_media_files",
                side_effect=CloudinaryError("provider rejected the upload"),
            ),
        ):
            response = self.client.post(reverse("estate:admin-listings"), {
                "name": "Media parcel",
                "location": "Accra",
                "size": "500 sqm",
                "price": "Contact us",
                "description": "Land with video.",
                "media": SimpleUploadedFile(
                    "walkthrough.mp4",
                    b"video-content",
                    content_type="video/mp4",
                ),
            })

        self.assertEqual(response.status_code, 502)
        self.assertIn("could not be uploaded", response.json()["error"])

    def test_cloudinary_storage_selects_video_storage(self):
        from .storage import ChunkedVideoMediaCloudinaryStorage, listing_media_storage

        with (
            override_settings(CLOUDINARY_STORAGE_CONFIGURED=True),
            override_settings(CLOUDINARY_STORAGE={
                "CLOUD_NAME": "test",
                "API_KEY": "test",
                "API_SECRET": "test",
            }),
            patch("estate.storage.MediaCloudinaryStorage") as image_storage,
        ):
            self.assertIs(listing_media_storage("image/jpeg"), image_storage.return_value)
            self.assertIsInstance(listing_media_storage("video/mp4"), ChunkedVideoMediaCloudinaryStorage)

    def test_video_cloudinary_storage_uses_chunked_upload(self):
        from .storage import ChunkedVideoMediaCloudinaryStorage

        with patch(
            "estate.storage.uploader.upload_large",
            return_value={"public_id": "media/listings/7/walkthrough"},
        ) as upload:
            storage = ChunkedVideoMediaCloudinaryStorage()
            stored_name = storage.save(
                "listings/7/walkthrough.mp4",
                SimpleUploadedFile("walkthrough.mp4", b"video-data", content_type="video/mp4"),
            )

        self.assertEqual(stored_name, "media/listings/7/walkthrough")
        self.assertEqual(upload.call_args.kwargs["resource_type"], "video")
        self.assertEqual(upload.call_args.kwargs["folder"], "media/listings/7")

    def test_cloudinary_media_serialization_does_not_make_remote_size_requests(self):
        from .views import serialize_media

        listing = LandListing.objects.create(
            name="Video parcel",
            location="Accra",
            size="500 sqm",
            price="Contact us",
            description="Land with a video.",
        )
        media = ListingMedia(
            listing=listing,
            file="media/listings/1/walkthrough",
            media_type="video/mp4",
            original_name="walkthrough.mp4",
        )
        with (
            override_settings(CLOUDINARY_STORAGE_CONFIGURED=True),
            patch("estate.views.listing_media_storage") as storage_factory,
        ):
            storage_factory.return_value.url.return_value = (
                "https://res.cloudinary.com/test/video/upload/media/listings/1/walkthrough.mp4"
            )
            result = serialize_media(media)

        self.assertTrue(result["available"])
        self.assertEqual(result["size"], 0)
        storage_factory.return_value.size.assert_not_called()

    def test_listing_accepts_multiple_media_and_appends_media_on_edit(self):
        with TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root, DEBUG=True):
                self.client.force_login(self.admin)
                listing_data = {
                    "name": "Media parcel",
                    "location": "Accra",
                    "size": "500 sqm",
                    "price": "Contact us",
                    "description": "Land with photos and video.",
                    "media": [
                        SimpleUploadedFile("plot.jpg", b"image-one", content_type="image/jpeg"),
                        SimpleUploadedFile("walkthrough.mp4", b"video-one", content_type="video/mp4"),
                    ],
                }
                response = self.client.post(reverse("estate:admin-listings"), listing_data)
                self.assertEqual(response.status_code, 200)
                listing_id = response.json()["listing"]["id"]
                self.assertCountEqual(
                    [item["type"] for item in response.json()["listing"]["media"]],
                    ["image/jpeg", "video/mp4"],
                )

                listing_data["media"] = [
                    SimpleUploadedFile("boundary.png", b"image-two", content_type="image/png"),
                ]
                response = self.client.post(
                    reverse("estate:admin-listing-detail", args=[listing_id]),
                    listing_data,
                )
                self.assertEqual(response.status_code, 200)
                media = response.json()["listing"]["media"]
                self.assertEqual(len(media), 3)
                self.assertCountEqual(
                    [item["type"] for item in media],
                    ["image/jpeg", "video/mp4", "image/png"],
                )

    def test_login_form_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.get(reverse("estate:admin-login"))
        response = client.post(reverse("estate:admin-login"), {
            "username": self.email,
            "password": self.password,
        })
        self.assertEqual(response.status_code, 403)
