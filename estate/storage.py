import os

from cloudinary import uploader
from cloudinary_storage.storage import MediaCloudinaryStorage, VideoMediaCloudinaryStorage
from django.conf import settings
from django.core.files.storage import default_storage


class ChunkedVideoMediaCloudinaryStorage(VideoMediaCloudinaryStorage):
    def _upload(self, name, content):
        options = {
            "use_filename": True,
            "resource_type": self._get_resource_type(name),
            "tags": self.TAG,
        }
        folder = os.path.dirname(name)
        if folder:
            options["folder"] = folder
        return uploader.upload_large(content, **options)


def listing_media_storage(media_type):
    if not settings.CLOUDINARY_STORAGE_CONFIGURED:
        return default_storage

    if media_type.startswith("video/"):
        return ChunkedVideoMediaCloudinaryStorage()
    return MediaCloudinaryStorage()
