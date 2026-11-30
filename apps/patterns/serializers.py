from decimal import Decimal

from rest_framework import serializers

from apps.categories.serializers import GenderSerializer, SeasonSerializer, TagSerializer
from apps.clothes.models import Clothes
from apps.clothes.serializers import id_list, optional_text
from apps.core.storage import IMAGE_URL_RE, PDF_URL_RE, thumb_url
from apps.patterns.models import FILE_TYPE_CHOICES, KIND_CHOICES, Pattern, PatternFile


class PatternInSerializer(serializers.Serializer):
    name = serializers.CharField(min_length=1, max_length=200)
    description = optional_text()
    brand = optional_text(100)
    material = optional_text(100)
    price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"))
    is_active = serializers.BooleanField(default=True)
    gender_id = serializers.IntegerField()
    season_id = serializers.IntegerField()
    tag_ids = id_list()
    clothes_ids = id_list()


class FileInSerializer(serializers.Serializer):
    url = serializers.CharField(min_length=1, max_length=500)
    kind = serializers.ChoiceField(choices=KIND_CHOICES)
    file_type = serializers.ChoiceField(choices=FILE_TYPE_CHOICES)
    sort_order = serializers.IntegerField(default=0)
    is_main = serializers.BooleanField(default=False)

    def validate(self, attrs):
        # preview = ochiq rasm, download = yopiq PDF; URL /admin/uploads'dan kelgan bo'lsin
        kind, file_type, url = attrs["kind"], attrs["file_type"], attrs["url"]
        if kind == "preview" and not (file_type == "image" and IMAGE_URL_RE.match(url)):
            raise serializers.ValidationError("Preview faqat yuklangan rasm bo'lishi mumkin")
        if kind == "download" and not (file_type == "pdf" and PDF_URL_RE.match(url)):
            raise serializers.ValidationError(
                "Yuklab olinadigan fayl faqat yuklangan PDF bo'lishi mumkin"
            )
        if kind == "download" and attrs["is_main"]:
            raise serializers.ValidationError("PDF asosiy rasm bo'la olmaydi")
        return attrs


class FileSerializer(serializers.ModelSerializer):
    thumb_url = serializers.SerializerMethodField()

    class Meta:
        model = PatternFile
        fields = ["id", "url", "kind", "file_type", "sort_order", "is_main", "thumb_url"]

    def get_thumb_url(self, obj: PatternFile) -> str | None:
        return thumb_url(obj.url) if obj.file_type == "image" else None


class ClothesBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Clothes
        fields = ["id", "name", "slug"]


class PatternSerializer(serializers.ModelSerializer):
    gender = GenderSerializer()
    season = SeasonSerializer()
    tags = TagSerializer(many=True)
    files = FileSerializer(many=True)
    clothes = ClothesBriefSerializer(many=True)

    class Meta:
        model = Pattern
        fields = [
            "id", "name", "slug", "description", "brand", "material", "price", "is_active",
            "views_count", "created_at", "gender", "season", "tags", "files", "clothes",
        ]
