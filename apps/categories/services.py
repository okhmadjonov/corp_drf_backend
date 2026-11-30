"""Kategoriya o'chirilishidan oldin u ishlatilayotganini tekshirish."""
from apps.core.exceptions import Conflict


def _raise_if_used(clothes: int, patterns: int) -> None:
    if clothes or patterns:
        parts = []
        if clothes:
            parts.append(f"{clothes} ta kiyim")
        if patterns:
            parts.append(f"{patterns} ta pattern")
        raise Conflict(
            f"O'chirib bo'lmaydi: {' va '.join(parts)}da ishlatilmoqda. "
            "Avval ularni o'zgartiring yoki o'chiring"
        )


def ensure_unused(field: str, item_id: int) -> None:
    """field: "gender" | "season" | "tags". Faqat tirik kiyim/patternlar sanaladi."""
    # kiyim va pattern modullari kategoriyalarni import qiladi -> aylanma import bo'lmasin
    from apps.clothes.models import Clothes
    from apps.patterns.models import Pattern

    lookup = {field: item_id}
    _raise_if_used(
        Clothes.objects.filter(**lookup).count(),
        Pattern.objects.filter(**lookup).count(),
    )
