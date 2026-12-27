from django.conf import settings
from django.core.files.storage import default_storage


def listing_media_storage(media_type):
    if not settings.CLOUDINARY_STORAGE_CONFIGURED:
        return default_storage

    from cloudinary_storage.storage import MediaCloudinaryStorage, VideoMediaCloudinaryStorage

    if media_type.startswith("video/"):
        return VideoMediaCloudinaryStorage()
    return MediaCloudinaryStorage()
