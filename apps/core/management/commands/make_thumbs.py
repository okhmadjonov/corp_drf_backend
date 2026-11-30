"""Thumbnail'i yo'q eski rasmlar uchun kichik nusxa yaratadi.

Ishlatish:
    python manage.py make_thumbs
"""
from django.core.management.base import BaseCommand

from apps.core.storage import IMAGE_URL_RE, ensure_dirs, make_thumbnail, public_dir, thumbs_dir


class Command(BaseCommand):
    help = "Thumbnail'i yo'q rasmlarga 480px WEBP nusxa yaratadi"

    def handle(self, *args, **options):
        ensure_dirs()
        made = failed = 0
        for path in sorted(public_dir().iterdir()):
            if not path.is_file() or not IMAGE_URL_RE.match(f"/media/{path.name}"):
                continue
            if (thumbs_dir() / f"{path.stem}.webp").exists():
                continue
            try:
                make_thumbnail(path)
                made += 1
            except (OSError, ValueError) as e:
                failed += 1
                self.stderr.write(f"XATO {path.name}: {e}")
        self.stdout.write(f"{made} ta thumbnail yaratildi, {failed} ta xato")
