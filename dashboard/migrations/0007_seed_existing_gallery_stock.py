import hashlib
import shutil
from pathlib import Path

from django.conf import settings
from django.db import migrations


STOCK_IMAGES = (
    ("g1.jpg", "Public Event", "Events"),
    ("g2.jpg", "Development Work", "Development"),
    ("g3.jpg", "Citizen Meeting", "Public Meetings"),
    ("g4.jpg", "Social Welfare", "Social Work"),
    ("g5.jpg", "Campaign Activity 01", "Campaigns"),
    ("g6.jpg", "Campaign Activity 02", "Campaigns"),
    ("g7.jpg", "Campaign Activity 03", "Campaigns"),
    ("g8.jpg", "Campaign Activity 04", "Campaigns"),
    ("1773209547824.jpg", "Community Moment 01", "Events"),
    ("1773209547829.jpg", "Community Moment 02", "Events"),
    ("1773209547838.jpg", "Community Moment 03", "Events"),
    ("1773209547852.jpg", "Community Moment 04", "Events"),
    ("1773209547856.jpg", "Community Moment 05", "Events"),
    ("1773209547869.jpg", "Community Moment 06", "Events"),
    ("1773209547873.jpg", "Community Moment 07", "Events"),
    ("1773209547883.jpg", "Community Moment 08", "Events"),
    ("project1.jpg", "Development Initiative 01", "Development"),
    ("project2.jpg", "Development Initiative 02", "Development"),
    ("sachin-about.jpg", "Public Engagement 01", "Events"),
    ("sachin.jpg", "Public Engagement 02", "Events"),
    ("s2.jpg", "Public Outreach 01", "Campaigns"),
    ("s3.jpg", "Public Outreach 02", "Campaigns"),
    ("s4.jpg", "Public Outreach 03", "Campaigns"),
    ("s5.jpg", "Public Outreach 04", "Campaigns"),
    ("s6.jpg", "Public Outreach 05", "Campaigns"),
    ("s8.jpg", "Public Outreach 06", "Campaigns"),
    ("lotus.png", "Bharatiya Janata Party Symbol", "Campaigns"),
)

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def file_digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def import_gallery_stock(apps, schema_editor):
    Gallery = apps.get_model("dashboard", "Gallery")
    database = schema_editor.connection.alias
    media_root = Path(settings.MEDIA_ROOT)
    gallery_root = media_root / "gallery"
    static_root = Path(settings.BASE_DIR) / "static" / "images"

    managed_digests = set()
    for entry in Gallery.objects.using(database).only("image").iterator():
        image_path = media_root / str(entry.image)
        if image_path.is_file():
            managed_digests.add(file_digest(image_path))

    available_files = {}
    if gallery_root.is_dir():
        for image_path in gallery_root.iterdir():
            if image_path.is_file() and image_path.suffix.lower() in IMAGE_SUFFIXES:
                available_files.setdefault(file_digest(image_path), image_path)

    for filename, title, category in STOCK_IMAGES:
        source = static_root / filename
        if not source.is_file():
            raise FileNotFoundError(f"Expected gallery stock image is missing: {source}")

        digest = file_digest(source)
        if digest in managed_digests:
            continue

        destination = available_files.get(digest)
        if destination is None:
            destination = gallery_root / f"managed-{digest[:12]}-{filename}"
            if destination.exists() and file_digest(destination) != digest:
                destination = gallery_root / f"managed-{digest}-{filename}"
            if not destination.exists():
                gallery_root.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
            available_files[digest] = destination

        image_name = destination.relative_to(media_root).as_posix()
        Gallery.objects.using(database).create(
            title=title,
            image=image_name,
            category=category,
        )
        managed_digests.add(digest)

    for image_path in available_files.values():
        digest = file_digest(image_path)
        if digest in managed_digests:
            continue
        Gallery.objects.using(database).create(
            title=image_path.stem.replace("_", " ").title(),
            image=image_path.relative_to(media_root).as_posix(),
            category="General",
        )
        managed_digests.add(digest)


class Migration(migrations.Migration):

    dependencies = [
        ("dashboard", "0006_copy_public_submissions_and_seed_schemes"),
    ]

    operations = [
        migrations.RunPython(import_gallery_stock, migrations.RunPython.noop),
    ]
