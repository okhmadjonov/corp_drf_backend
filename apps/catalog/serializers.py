"""Sayt (ommaviy) javoblari: kartalar va batafsil sahifalar."""
from rest_framework import serializers

from apps.categories.serializers import GenderSerializer, SeasonSerializer, TagSerializer
from apps.clothes.models import Clothes
from apps.clothes.serializers import ClothesSerializer
from apps.core.storage import thumb_url
from apps.patterns.models import Pattern, PatternFile
from apps.patterns.serializers import ClothesBriefSerializer, FileSerializer


def _sorted_images(items) -> list:
    """Asosiy rasm birinchi, keyin sort_order, keyin id."""
    return sorted(items, key=lambda i: (not i.is_main, i.sort_order, i.id))


class CatalogParams(serializers.Serializer):
    """?gender_id=&season_id=&q=&tag=&sort=new|popular (limit/offset -> Page)."""

    gender_id = serializers.IntegerField(required=False)
    season_id = serializers.IntegerField(required=False)
    q = serializers.CharField(required=False, allow_blank=True)
    tag = serializers.CharField(required=False, allow_blank=True, help_text="teg slug")
    sort = serializers.ChoiceField(choices=["new", "popular"], default="new")
    with_image = serializers.BooleanField(
        required=False, default=False, help_text="faqat rasmi bor mahsulotlar (bosh sahifa lentasi)"
    )


class ClothesCardSerializer(serializers.ModelSerializer):
    gender = GenderSerializer()
    season = SeasonSerializer()
    main_image = serializers.SerializerMethodField()
    main_thumb = serializers.SerializerMethodField()
    min_price = serializers.SerializerMethodField()

    class Meta:
        model = Clothes
        fields = [
            "id", "name", "slug", "brand", "views_count", "gender", "season",
            "main_image", "main_thumb", "min_price",
        ]

    def _main(self, obj: Clothes):
        images = _sorted_images(obj.images.all())
        return images[0] if images else None

    def get_main_image(self, obj: Clothes) -> str | None:
        main = self._main(obj)
        return main.url if main else None

    def get_main_thumb(self, obj: Clothes) -> str | None:
        main = self._main(obj)
        return thumb_url(main.url) if main else None

    def get_min_price(self, obj: Clothes) -> str | None:
        prices = [v.price for v in obj.variants.all()]
        return str(min(prices)) if prices else None  # Decimal -> "100000.00"


def _preview_file(obj: Pattern):
    """Patternning asosiy preview rasmi (prefetch qilingan files'dan)."""
    previews = [f for f in obj.files.all() if f.kind == "preview" and f.file_type == "image"]
    previews = _sorted_images(previews)
    return previews[0] if previews else None


class PatternCardSerializer(serializers.ModelSerializer):
    gender = GenderSerializer()
    season = SeasonSerializer()
    preview_image = serializers.SerializerMethodField()
    preview_thumb = serializers.SerializerMethodField()

    class Meta:
        model = Pattern
        fields = [
            "id", "name", "slug", "brand", "views_count", "price", "gender", "season",
            "preview_image", "preview_thumb",
        ]

    def _preview(self, obj: Pattern):
        return _preview_file(obj)

    def get_preview_image(self, obj: Pattern) -> str | None:
        preview = self._preview(obj)
        return preview.url if preview else None

    def get_preview_thumb(self, obj: Pattern) -> str | None:
        preview = self._preview(obj)
        return thumb_url(preview.url) if preview else None


class ClothesPatternSerializer(serializers.ModelSerializer):
    """Kiyim sahifasida yonida chiqadigan pattern: rasmi, narxi va yuklab olinadigan fayli bormi.
    Fayllarning o'zi (URL'lari) bu yerda hech qachon chiqmaydi."""

    preview_image = serializers.SerializerMethodField()
    preview_thumb = serializers.SerializerMethodField()
    has_download = serializers.SerializerMethodField()

    class Meta:
        model = Pattern
        fields = ["id", "name", "slug", "price", "preview_image", "preview_thumb", "has_download"]

    def get_preview_image(self, obj: Pattern) -> str | None:
        preview = _preview_file(obj)
        return preview.url if preview else None

    def get_preview_thumb(self, obj: Pattern) -> str | None:
        preview = _preview_file(obj)
        return thumb_url(preview.url) if preview else None

    def get_has_download(self, obj: Pattern) -> bool:
        return any(f.kind == "download" for f in obj.files.all())


class ClothesDetailSerializer(ClothesSerializer):
    """Admin javobi bilan bir xil, faqat patternlar rasm va narxi bilan;
    nofaol patternlar queryset'da (Prefetch) yashiriladi."""

    patterns = ClothesPatternSerializer(many=True)


class PatternDetailSerializer(serializers.ModelSerializer):
    """Pullik "download" fayllar va nofaol kiyimlar queryset'da (Prefetch) yashiriladi."""

    gender = GenderSerializer()
    season = SeasonSerializer()
    tags = TagSerializer(many=True)
    files = FileSerializer(many=True)
    clothes = ClothesBriefSerializer(many=True)
    has_download = serializers.SerializerMethodField()

    class Meta:
        model = Pattern
        fields = [
            "id", "name", "slug", "description", "brand", "material", "price", "views_count",
            "gender", "season", "tags", "files", "clothes", "has_download",
        ]

    def get_has_download(self, obj: Pattern) -> bool:
        # files'da faqat preview'lar prefetch qilingan -> alohida tekshiriladi
        return PatternFile.objects.filter(pattern_id=obj.id, kind="download").exists()
