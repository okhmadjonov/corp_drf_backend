"""Hech bir yozuvga biriktirilmagan (yetim) yuklangan fayllarni topadi.

Ishlatish:
    python manage.py cleanup_uploads            # faqat ro'yxatni ko'rsatadi
    python manage.py cleanup_uploads --delete   # haqiqatan o'chiradi

Yangi yuklangan, lekin hali formaga saqlanmagan fayllar o'chib ketmasligi uchun
MIN_AGE_HOURS dan yosh fayllarga tegilmaydi. Soft-delete qilingan yozuvlardagi
fayllar ham "ishlatilayotgan" hisoblanadi (yozuvni tiklash imkoni saqlanadi).
"""
import time

from django.core.management.base import BaseCommand

from apps.clothes.models import ClothesImage
from apps.core.storage import private_dir, public_dir, thumbs_dir
from apps.patterns.models import PatternFile

MIN_AGE_HOURS = 24


def _used_names() -> set[str]:
    # all_objects: o'chirilganlar ham hisobga olinadi
    urls = list(ClothesImage.all_objects.values_list("url", flat=True))
    urls += list(PatternFile.all_objects.values_list("url", flat=True))
    return {u.rsplit("/", 1)[-1] for u in urls}


class Command(BaseCommand):
    help = "Ishlatilmagan yuklangan fayllarni topadi (--delete bilan o'chiradi)"

    def add_arguments(self, parser):
        parser.add_argument("--delete", action="store_true", help="haqiqatan o'chirish")

    def handle(self, *args, **options):
        delete = options["delete"]
        used = _used_names()
        cutoff = time.time() - MIN_AGE_HOURS * 3600
        orphans = [
            p
            for d in (public_dir(), private_dir())
            if d.exists()
            for p in d.iterdir()
            if p.is_file() and p.name not in used and p.stat().st_mtime < cutoff
        ]

        total = sum(p.stat().st_size for p in orphans)
        for p in orphans:
            self.stdout.write(str(p))
            if delete:
                p.unlink()
                (thumbs_dir() / f"{p.stem}.webp").unlink(missing_ok=True)

        action = "o'chirildi" if delete else "topildi (o'chirish uchun --delete)"
        self.stdout.write(f"{len(orphans)} ta fayl, {total / 1024 / 1024:.1f} MB {action}")
