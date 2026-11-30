"""Yuklangan fayllar: rasmlar ochiq (/media), PDF'lar yopiq (private/).

Yo'llar har safar settings'dan o'qiladi (testlarda vaqtinchalik papkaga almashtirish uchun).
"""
import io
import re
import uuid
from pathlib import Path

from django.conf import settings
from PIL import Image, ImageOps, UnidentifiedImageError
from rest_framework import status
from rest_framework.exceptions import APIException, NotFound

from apps.core.exceptions import BadRequest

THUMB_SIZE = (480, 640)  # karta 3:4 nisbatda ko'rsatiladi

# Faqat save_upload() yaratgan URL'lar qabul qilinadi
IMAGE_URL_RE = re.compile(r"^/media/[0-9a-f]{32}\.(jpg|png|webp)$")
PDF_URL_RE = re.compile(r"^private/[0-9a-f]{32}\.pdf$")


class TooLarge(APIException):
    status_code = status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
    default_detail = "Fayl juda katta"


def public_dir() -> Path:
    return Path(settings.MEDIA_ROOT)


def thumbs_dir() -> Path:
    return public_dir() / "thumbs"


def private_dir() -> Path:
    return Path(settings.PRIVATE_ROOT)


def max_bytes() -> dict[str, int]:
    return {
        "image": settings.MAX_IMAGE_MB * 1024 * 1024,
        "pdf": settings.MAX_PDF_MB * 1024 * 1024,
    }


def ensure_dirs() -> None:
    thumbs_dir().mkdir(parents=True, exist_ok=True)
    private_dir().mkdir(parents=True, exist_ok=True)


def _detect(data: bytes) -> tuple[str, str] | None:
    """Fayl turini nomiga emas, ichidagi baytlarga qarab aniqlaydi."""
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg", "image"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png", "image"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp", "image"
    if data.startswith(b"%PDF-"):
        return "pdf", "pdf"
    return None


def make_thumbnail(source: Path) -> Path:
    """Rasmning kichik WEBP nusxasini thumbs/ ga yozadi."""
    target = thumbs_dir() / f"{source.stem}.webp"
    with Image.open(source) as opened:
        img = ImageOps.exif_transpose(opened)  # telefon rasmlari ag'darilib qolmasin
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGBA" if "A" in img.getbands() else "RGB")
        img.thumbnail(THUMB_SIZE)
        img.save(target, "WEBP", quality=80, method=4)
    return target


def thumb_url(url: str | None) -> str | None:
    """Rasm URL'idan thumbnail URL'ini beradi; thumbnail yo'q bo'lsa asl URL."""
    if not url or not IMAGE_URL_RE.match(url):
        return url
    stem = Path(url).stem
    if (thumbs_dir() / f"{stem}.webp").exists():
        return f"/media/thumbs/{stem}.webp"
    return url


def private_path(url: str) -> Path:
    """private/<nom>.pdf URL'ini diskdagi yo'lga aylantiradi (path traversal'siz)."""
    if not PDF_URL_RE.match(url):
        raise NotFound("Fayl topilmadi")
    path = private_dir() / Path(url).name
    if not path.is_file():
        raise NotFound("Fayl diskda topilmadi")
    return path


def _check_image(data: bytes) -> None:
    try:
        with Image.open(io.BytesIO(data)) as img:
            img.verify()  # buzilgan yoki soxta rasmni ushlaydi
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        raise BadRequest("Rasm fayli buzilgan")


def save_upload(file) -> dict:
    limits = max_bytes()
    data = file.read(max(limits.values()) + 1)

    detected = _detect(data)
    if not detected:
        raise BadRequest("Faqat JPG, PNG, WEBP yoki PDF yuklash mumkin")
    ext, file_type = detected

    if len(data) > limits[file_type]:
        raise TooLarge(f"Fayl {limits[file_type] // (1024 * 1024)} MB dan katta")

    ensure_dirs()
    name = f"{uuid.uuid4().hex}.{ext}"
    if file_type == "pdf":
        (private_dir() / name).write_bytes(data)
        return {"url": f"private/{name}", "thumb_url": None, "file_type": "pdf", "size": len(data)}

    _check_image(data)
    path = public_dir() / name
    path.write_bytes(data)
    try:
        make_thumbnail(path)
    except (OSError, ValueError):
        path.unlink(missing_ok=True)
        raise BadRequest("Rasmni qayta ishlab bo'lmadi")
    url = f"/media/{name}"
    return {"url": url, "thumb_url": thumb_url(url), "file_type": "image", "size": len(data)}
