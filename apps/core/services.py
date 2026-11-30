"""Bir nechta modulda ishlatiladigan yordamchilar (FastAPI'dagi core/crud.py)."""
from django.db.models import QuerySet

from apps.core.exceptions import BadRequest


def check_exists(model, item_id: int, label: str) -> None:
    if not model.objects.filter(id=item_id).exists():
        raise BadRequest(f"{label} topilmadi")


def alive_by_ids(model, ids: list[int], label: str) -> list:
    ids = list(dict.fromkeys(ids))  # takrorlarsiz, tartib saqlanadi
    if not ids:
        return []
    rows = list(model.objects.filter(id__in=ids))
    if len(rows) != len(ids):
        raise BadRequest(f"{label} topilmadi")
    return rows


def keep_single_main(siblings: QuerySet, keep_id: int) -> None:
    """Bitta ota-yozuvda faqat bitta asosiy rasm qoladi."""
    siblings.exclude(id=keep_id).update(is_main=False)
