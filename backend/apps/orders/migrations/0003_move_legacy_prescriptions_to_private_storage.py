from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import migrations


def move_legacy_files(apps, schema_editor):
    Prescription = apps.get_model("orders", "Prescription")
    storage = Prescription._meta.get_field("file").storage
    media_root = Path(settings.MEDIA_ROOT)

    for prescription in Prescription.objects.exclude(file="").iterator():
        name = prescription.file.name
        old_path = media_root.joinpath(*name.split("/"))
        if not old_path.is_file():
            continue

        private_name = storage.save(name, ContentFile(old_path.read_bytes()))
        prescription.file.name = private_name
        prescription.save(update_fields=["file"])
        old_path.unlink()


class Migration(migrations.Migration):
    dependencies = [("orders", "0002_prescription_updated_at_alter_order_status_and_more")]

    operations = [migrations.RunPython(move_legacy_files, migrations.RunPython.noop)]
