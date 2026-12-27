import os

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email


class Command(BaseCommand):
    help = "Create the deployment superuser from environment variables if it does not exist."

    def handle(self, *args, **options):
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip()
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
        if not email or not password:
            raise CommandError(
                "Set DJANGO_SUPERUSER_EMAIL and DJANGO_SUPERUSER_PASSWORD in the host environment."
            )
        try:
            validate_email(email)
        except ValidationError as error:
            raise CommandError("DJANGO_SUPERUSER_EMAIL must be a valid email address.") from error

        user_model = get_user_model()
        user, created = user_model.objects.get_or_create(
            **{user_model.USERNAME_FIELD: email},
            defaults={"email": email, "is_staff": True, "is_superuser": True},
        )
        if created:
            user.set_password(password)
            user.save(update_fields=("password",))
        elif not user.is_superuser:
            raise CommandError("The deployment email belongs to a non-superuser account.")

        self.stdout.write("Deployment superuser is ready.")
