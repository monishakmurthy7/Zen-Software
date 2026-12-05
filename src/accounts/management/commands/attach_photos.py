from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files import File
from django.core.management.base import BaseCommand

EXTS = (".jpg", ".jpeg", ".png", ".webp")


class Command(BaseCommand):
    help = "Attach profile photos from seed_photos/ to users, matched by username."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Replace existing photos")

    def handle(self, *args, **opts):
        folder = Path(settings.BASE_DIR).parent / "seed_photos"
        if not folder.exists():
            self.stdout.write(self.style.WARNING(f"No folder at {folder}"))
            return

        User = get_user_model()
        done = skipped = missing = 0
        for user in User.objects.all():
            key = user.username.split("@")[0]
            path = next((folder / f"{key}{e}" for e in EXTS if (folder / f"{key}{e}").exists()), None)
            if path is None:
                missing += 1
                continue
            if user.photo and not opts["force"]:
                skipped += 1
                continue
            with path.open("rb") as f:
                user.photo.save(path.name, File(f), save=True)
            done += 1
            self.stdout.write(f"attached {path.name} -> {user.username}")

        self.stdout.write(self.style.SUCCESS(
            f"Done: {done} attached, {skipped} already had a photo, {missing} users without a file"
        ))