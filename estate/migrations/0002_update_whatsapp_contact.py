from django.db import migrations


WHATSAPP_NUMBER = "2347045866425"


def update_whatsapp_number(apps, schema_editor):
    SiteSettings = apps.get_model("estate", "SiteSettings")
    settings, _ = SiteSettings.objects.using(schema_editor.connection.alias).get_or_create(pk=1)
    settings.whatsapp_number = WHATSAPP_NUMBER
    settings.save(update_fields=("whatsapp_number", "updated_at"))


def clear_whatsapp_number(apps, schema_editor):
    SiteSettings = apps.get_model("estate", "SiteSettings")
    settings = SiteSettings.objects.using(schema_editor.connection.alias).filter(
        pk=1,
        whatsapp_number=WHATSAPP_NUMBER,
    ).first()
    if settings:
        settings.whatsapp_number = ""
        settings.save(update_fields=("whatsapp_number", "updated_at"))


class Migration(migrations.Migration):

    dependencies = [
        ("estate", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(update_whatsapp_number, clear_whatsapp_number),
    ]
