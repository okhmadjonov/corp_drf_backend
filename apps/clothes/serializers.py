from decimal import Decimal

from rest_framework import serializers

from apps.categories.serializers import GenderSerializer, SeasonSerializer, TagSerializer
from apps.clothes.models import Clothes, ClothesImage, ClothingVariant
from apps.core.storage import IMAGE_URL_RE, thumb_url
from apps.patterns.models import Pattern


def optional_text(max_length: int | None = None) -> serializers.CharField:
    """null, "" yoki yuborilmagan -> ruxsat (FastAPI'dagi `str | None = None`)."""
    return serializers.CharField(
        max_length=max_length, allow_null=True, allow_blank=True, required=False, default=None
    )


def id_list() -> serializers.ListField:
    return serializers.ListField(child=serializers.IntegerField(), default=list)


# ---- kirish (so'rov) ----

class ClothesInSerializer(serializers.Serializer):
    name = serializers.CharField(min_length=1, max_length=200)
    description = optional_text()
    brand = optional_text(100)
    material = optional_text(100)
    is_active = serializers.BooleanField(default=True)
    gender_id = serializers.IntegerField()
    season_id = serializers.IntegerField()
    tag_ids = id_list()
    pattern_ids = id_list()


class VariantInSerializer(serializers.Serializer):
    size = serializers.CharField(min_length=1, max_length=20)
    color = serializers.CharField(min_length=1, max_length=50)
    price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))
    stock_quantity = serializers.IntegerField(min_value=0, default=0)
    sku = serializers.CharField(min_length=1, max_length=64)


class ImageInSerializer(serializers.Serializer):
    url = serializers.CharField(min_length=1, max_length=500)
    sort_order = serializers.IntegerField(default=0)
    is_main = serializers.BooleanField(default=False)

    def validate_url(self, value: str) -> str:
        if not IMAGE_URL_RE.match(value):
            raise serializers.ValidationError("Rasm /admin/uploads orqali yuklangan bo'lishi kerak")
        return value


# ---- chiqish (javob) ----

class VariantSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClothingVariant
        fields = ["id", "size", "color", "price", "stock_quantity", "sku"]


class ImageSerializer(serializers.ModelSerializer):
    thumb_url = serializers.SerializerMethodField()

    class Meta:
        model = ClothesImage
        fields = ["id", "url", "sort_order", "is_main", "thumb_url"]

    def get_thumb_url(self, obj: ClothesImage) -> str | None:
        return thumb_url(obj.url)


class PatternBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Pattern
        fields = ["id", "name", "slug"]


class ClothesSerializer(serializers.ModelSerializer):
    """O'chirilgan teg/variant/rasm/patternlar ko'rinmaydi: bog'lanishlar
    `objects` (AliveManager) orqali o'qiladi."""

    gender = GenderSerializer()
    season = SeasonSerializer()
    tags = TagSerializer(many=True)
    variants = VariantSerializer(many=True)
    images = ImageSerializer(many=True)
    patterns = PatternBriefSerializer(many=True)

    class Meta:
        model = Clothes
        fields = [
            "id", "name", "slug", "description", "brand", "material", "is_active",
            "views_count", "created_at", "gender", "season", "tags", "variants",
            "images", "patterns",
        ]
