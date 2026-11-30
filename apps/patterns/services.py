from django.db import transaction
from rest_framework.exceptions import NotFound

from apps.categories.models import Gender, Season, Tag
from apps.clothes.models import Clothes
from apps.core.models import soft_delete_all
from apps.core.services import alive_by_ids, check_exists
from apps.core.utils import unique_slug
from apps.patterns.models import Pattern, PatternFile

FIELDS = (
    "name", "description", "brand", "material", "price", "is_active", "gender_id", "season_id",
)


def pattern_queryset():
    return (
        Pattern.objects.select_related("gender", "season")
        .prefetch_related("tags", "clothes", "files")
    )


def get_pattern(pattern_id: int) -> Pattern:
    item = pattern_queryset().filter(id=pattern_id).first()
    if not item:
        raise NotFound("Pattern topilmadi")
    return item


def _apply(item: Pattern, data: dict) -> tuple[list, list]:
    check_exists(Gender, data["gender_id"], "Gender")
    check_exists(Season, data["season_id"], "Season")
    for key in FIELDS:
        setattr(item, key, data[key])
    return (
        alive_by_ids(Tag, data["tag_ids"], "Teg"),
        alive_by_ids(Clothes, data["clothes_ids"], "Kiyim"),
    )


@transaction.atomic
def create_pattern(user, data: dict) -> Pattern:
    item = Pattern(slug=unique_slug(Pattern, data["name"]), created_by=user)
    tags, clothes = _apply(item, data)
    item.save()
    item.tags.set(tags)
    item.clothes.set(clothes)
    return get_pattern(item.id)


@transaction.atomic
def update_pattern(user, pattern_id: int, data: dict) -> Pattern:
    item = get_pattern(pattern_id)
    tags, clothes = _apply(item, data)
    item.updated_by = user
    item.save()
    item.tags.set(tags)
    item.clothes.set(clothes)
    return get_pattern(pattern_id)


@transaction.atomic
def delete_pattern(user, pattern_id: int) -> None:
    item = get_pattern(pattern_id)
    item.soft_delete(user)
    soft_delete_all(item.files.all(), user)


def get_file(pattern_id: int, file_id: int) -> PatternFile:
    f = PatternFile.objects.filter(id=file_id, pattern_id=pattern_id).first()
    if not f:
        raise NotFound("Fayl topilmadi")
    return f
