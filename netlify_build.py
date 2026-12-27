import os
import shutil
from pathlib import Path
from urllib.parse import urlparse

import django
from django.template.loader import render_to_string


BASE_DIR = Path(__file__).resolve().parent
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()


def main():
    api_base_url = os.environ.get("DJANGO_API_BASE_URL", "").strip().rstrip("/")
    parsed_api_url = urlparse(api_base_url)
    if (
        parsed_api_url.scheme != "https"
        or not parsed_api_url.netloc
        or parsed_api_url.path not in ("", "/")
        or parsed_api_url.query
        or parsed_api_url.fragment
        or parsed_api_url.username
        or parsed_api_url.password
    ):
        raise SystemExit("Set DJANGO_API_BASE_URL to the HTTPS origin of the Django backend.")

    output_dir = BASE_DIR / "dist"
    output_dir.mkdir(exist_ok=True)
    shutil.copytree(BASE_DIR / "static", output_dir / "static", dirs_exist_ok=True)
    index_html = render_to_string(
        "estate/index.html",
        {"api_base_url": api_base_url},
    )
    (output_dir / "index.html").write_text(index_html, encoding="utf-8")


if __name__ == "__main__":
    main()
