from django.db import transaction
from rest_framework.exceptions import NotFound

from apps.categories.models import Gender, Season, Tag
from apps.clothes.models import Clothes
from apps.core.models import soft_delete_all
from apps.core.services import alive_by_ids, check_exists
from apps.core.utils import unique_slug

FIELDS = ("name", "description", "brand", "material", "is_active", "gender_id", "season_id")


def clothes_queryset():
    """N+1 bo'lmasligi uchun bog'lanishlar oldindan yuklanadi."""
    return (
        Clothes.objects.select_related("gender", "season")
        .prefetch_related("tags", "patterns", "variants", "images")
    )


def get_clothes(clothes_id: int) -> Clothes:
    item = clothes_queryset().filter(id=clothes_id).first()
    if not item:
        raise NotFound("Kiyim topilmadi")
    return item


def _apply(item: Clothes, data: dict) -> tuple[list, list]:
    check_exists(Gender, data["gender_id"], "Gender")
    check_exists(Season, data["season_id"], "Season")
    for key in FIELDS:
        setattr(item, key, data[key])
    # tekshiruv saqlashdan OLDIN: xato bo'lsa hech narsa yozilmaydi
    from apps.patterns.models import Pattern

    return (
        alive_by_ids(Tag, data["tag_ids"], "Teg"),
        alive_by_ids(Pattern, data["pattern_ids"], "Pattern"),
    )


@transaction.atomic
def create_clothes(user, data: dict) -> Clothes:
    item = Clothes(slug=unique_slug(Clothes, data["name"]), created_by=user)
    tags, patterns = _apply(item, data)
    item.save()
    item.tags.set(tags)
    item.patterns.set(patterns)
    return get_clothes(item.id)


@transaction.atomic
def update_clothes(user, clothes_id: int, data: dict) -> Clothes:
    item = get_clothes(clothes_id)
    tags, patterns = _apply(item, data)  # slug o'zgarmaydi (URL barqaror qoladi)
    item.updated_by = user
    item.save()
    item.tags.set(tags)
    item.patterns.set(patterns)
    return get_clothes(clothes_id)


@transaction.atomic
def delete_clothes(user, clothes_id: int) -> None:
    item = get_clothes(clothes_id)
    item.soft_delete(user)
    # variantlar ham o'chadi (aks holda SKU band qolib ketadi) va rasmlar
    soft_delete_all(item.variants.all(), user)
    soft_delete_all(item.images.all(), user)
