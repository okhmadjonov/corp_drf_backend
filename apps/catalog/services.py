from django.db.models import Exists, F, OuterRef, Prefetch
from rest_framework.exceptions import NotFound

from apps.clothes.models import Clothes, ClothesImage
from apps.patterns.models import Pattern, PatternFile


def clothes_cards():
    """Saytda faqat faol (va tirik) kiyimlar."""
    return (
        Clothes.objects.filter(is_active=True)
        .select_related("gender", "season")
        .prefetch_related("variants", "images")
    )


def pattern_cards():
    return (
        Pattern.objects.filter(is_active=True)
        .select_related("gender", "season")
        .prefetch_related("files")
    )


def _has_image(model):
    """Rasmi bor mahsulotlar: kiyimda tirik rasm, patternda tirik preview rasm."""
    if model is Clothes:
        return Exists(ClothesImage.objects.filter(clothes=OuterRef("pk")))
    return Exists(
        PatternFile.objects.filter(pattern=OuterRef("pk"), kind="preview", file_type="image")
    )


def apply_filters(qs, params: dict):
    if params.get("gender_id"):
        qs = qs.filter(gender_id=params["gender_id"])
    if params.get("season_id"):
        qs = qs.filter(season_id=params["season_id"])
    if params.get("q"):
        qs = qs.filter(name__icontains=params["q"])  # % va _ escape qilinadi
    if params.get("with_image"):
        qs = qs.filter(_has_image(qs.model))
    if params.get("tag"):
        # bitta filter() ichida: o'sha tegning o'zi tirik bo'lishi shart
        qs = qs.filter(tags__slug=params["tag"], tags__is_deleted=False)
    if params.get("sort") == "popular":
        return qs.order_by("-views_count", "-id")
    return qs.order_by("-id")


def _open(qs, slug: str, label: str):
    """Faol mahsulotni topadi, ko'rishlar sonini atomik oshiradi va qaytaradi."""
    item_id = qs.model.objects.filter(slug=slug, is_active=True).values_list("id", flat=True).first()
    if not item_id:
        raise NotFound(f"{label} topilmadi")
    # F() -> "views_count = views_count + 1" bazaning o'zida (parallel so'rovlarda yo'qolmaydi)
    qs.model.objects.filter(id=item_id).update(views_count=F("views_count") + 1)
    return qs.get(id=item_id)


def clothes_detail(slug: str) -> Clothes:
    qs = (
        Clothes.objects.select_related("gender", "season")
        .prefetch_related(
            "tags", "variants", "images",
            # fayllar: preview rasm va "yuklab olinadigan fayl bormi" uchun (URL'lari chiqmaydi)
            Prefetch("patterns", queryset=Pattern.objects.filter(is_active=True)
                     .prefetch_related("files")),
        )
    )
    return _open(qs, slug, "Kiyim")


def pattern_detail(slug: str) -> Pattern:
    qs = (
        Pattern.objects.select_related("gender", "season")
        .prefetch_related(
            "tags",
            # pullik "download" fayllar hech qachon ommaga chiqmaydi
            Prefetch("files", queryset=PatternFile.objects.filter(kind="preview")),
            Prefetch("clothes", queryset=Clothes.objects.filter(is_active=True)),
        )
    )
    return _open(qs, slug, "Pattern")
