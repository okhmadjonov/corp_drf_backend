import re
from typing import Any, cast

from rest_framework.serializers import Serializer


def validate(serializer_class: type[Serializer], data) -> dict[str, Any]:
    """Serializer bilan tekshiradi (xato bo'lsa -> 422) va toza ma'lumotni dict qilib qaytaradi.
    validated_data'ning DRF'dagi turi noaniq, shu sabab dict'ga aniq keltiriladi."""
    serializer = serializer_class(data=data)
    serializer.is_valid(raise_exception=True)
    return cast(dict[str, Any], serializer.validated_data)

_APOSTROPHES = "'`ʻʼ’‘"

# O'zbek va rus kirill harflari -> lotin (slug uchun)
_CYRILLIC = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo",
    "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "x", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "",
    "ы": "i", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    "ў": "o", "қ": "q", "ғ": "g", "ҳ": "h",
}


def slugify(text: str) -> str:
    text = text.lower()
    for ch in _APOSTROPHES:
        text = text.replace(ch, "")
    text = "".join(_CYRILLIC.get(ch, ch) for ch in text)
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def unique_slug(model, text: str) -> str:
    """Tiriklar orasida band bo'lmagan slug: ko'ylak, ko'ylak-2, ko'ylak-3..."""
    base = slugify(text) or "item"
    slug, n = base, 2
    while model.objects.filter(slug=slug).exists():
        slug = f"{base}-{n}"
        n += 1
    return slug
