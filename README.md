# OCHUDO LANDS AND ESTATE

The site and protected admin dashboard run with Django. Django stores listings, WhatsApp settings, and uploaded listing media in its database and media directory. Admin sign-in uses Django superusers; no password is stored in the frontend.

## Local setup

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Choose a username and email for the superuser when prompted. Enter the password at Django's terminal prompt; do not put it in a source file.

Open the public site at `http://127.0.0.1:8000/` and the admin dashboard at `http://127.0.0.1:8000/admin4111/`. Django's built-in model admin is also available at `/django-admin/`.

In the dashboard's WhatsApp settings panel, enter the contact number with its country code using 7–15 digits, then save it. Save a different number any time to replace it; leave the field blank and save to clear it.

The public contact section displays the business email and address. The WhatsApp number is managed in the admin dashboard.

## Production

Set a unique `DJANGO_SECRET_KEY`, set `DJANGO_DEBUG=false`, and set `DJANGO_ALLOWED_HOSTS` to the deployed hostnames. Configure production database, persistent media storage, HTTPS, and static file serving before deployment. Do not use Django's development server in production.

### Django backend on Vercel

Vercel detects the Django project from `manage.py` and serves collected static files. Set `DJANGO_SECRET_KEY` and `DATABASE_URL` in the Vercel project environment for **Production, Preview, and Development**. Use a persistent PostgreSQL database for `DATABASE_URL`; SQLite and uploaded media on a Vercel Function are not persistent. The build runs Django migrations against that database. Set `DJANGO_ALLOWED_HOSTS` for any custom domains. Vercel deployment hostnames are allowed automatically. Configure persistent object storage for uploaded listing media before enabling uploads in production.

### Netlify frontend

Netlify serves the generated static homepage from `dist/`; the Django API and admin run on a separate backend. `netlify.toml` sets `DJANGO_API_BASE_URL` to the Render service URL defined below; override it in Netlify if the backend URL differs. On the backend, set `CORS_ALLOWED_ORIGINS` to the Netlify site origin, such as `https://ochudo-lands.netlify.app`. Add any Netlify custom domain to that comma-separated origin list as well. Netlify's build fails with a clear error if the backend URL is missing or invalid.

### Render preview backend

Create a Render Blueprint from this repository's `render.yaml` to provision the Django API and PostgreSQL database. Render prompts securely for `DJANGO_SUPERUSER_EMAIL` and `DJANGO_SUPERUSER_PASSWORD` when creating the Blueprint. Configure `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET` in the Render service environment to enable persistent image and video uploads. Keep these credentials out of source control. Production uploads are disabled until all three values are set; local development continues to use the filesystem.

The free Render database expires after 30 days and the web service may spin down. Previously uploaded files on Render's local filesystem are not migrated to Cloudinary; files reported as unavailable must be selected and uploaded again after Cloudinary is configured.

## Website imagery

The land and home photographs are sourced from Unsplash and bundled locally in `static/estate/images/`:

- [Farmland landscape](https://images.unsplash.com/photo-1500382017468-9049fed747ef)
- [Vast meadow and forest landscape](https://unsplash.com/photos/mountain-covered-with-green-leafed-trees-YhZt03_OJKs) by [Kseniia Rastvorova](https://unsplash.com/@hixenia)
- [Pine forest](https://unsplash.com/photos/pine-trees-nTRDnDdDYk8) by [Matt Artz](https://unsplash.com/@mattartz)
- [Ground being prepared with a bulldozer](https://unsplash.com/photos/bulldozer-working-on-a-dirt-construction-site-1aAV98wetYY) by [Siborey Sean](https://unsplash.com/@siborey)
- [Building foundation](https://unsplash.com/photos/aerial-view-of-gray-concrete-building-rsGd-rXFGkM) by [Scott Blake](https://unsplash.com/@sunburned_surveyor)
- [Completed residential home](https://images.unsplash.com/photo-1600047509807-ba8f99d2cdde)
- [Modern house](https://images.unsplash.com/photo-1600596542815-ffad4c1539a9)
- [Investment opportunity home](https://images.unsplash.com/photo-1600585154340-be6161a56a0c)
- [Partnership opportunity interior](https://images.unsplash.com/photo-1600607687920-4e2a09cf159d)

They are used under the [Unsplash License](https://unsplash.com/license).
