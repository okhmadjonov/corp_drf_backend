from rest_framework import serializers

from apps.accounts.models import User
from apps.core.storage import thumb_url
from apps.downloads.models import APPROVED, REJECTED, STATUS_CHOICES, DownloadRequest
from apps.patterns.models import Pattern


class DownloadRequestInSerializer(serializers.Serializer):
    pattern_id = serializers.IntegerField()


class AdminListParams(serializers.Serializer):
    status = serializers.ChoiceField(choices=STATUS_CHOICES, required=False)
    q = serializers.CharField(required=False, allow_blank=True,
                              help_text="login, ism yoki pattern nomi bo'yicha")


class DecisionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[(APPROVED, APPROVED), (REJECTED, REJECTED)])


class RequestUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "login", "full_name"]


class RequestPatternSerializer(serializers.ModelSerializer):
    preview_thumb = serializers.SerializerMethodField()

    class Meta:
        model = Pattern
        fields = ["id", "name", "slug", "preview_thumb"]

    def get_preview_thumb(self, obj: Pattern) -> str | None:
        previews = sorted(
            (f for f in obj.files.all() if f.kind == "preview" and f.file_type == "image"),
            key=lambda f: (not f.is_main, f.sort_order, f.id),
        )
        return thumb_url(previews[0].url) if previews else None


class DownloadFileSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    file_type = serializers.CharField()


class DownloadRequestSerializer(serializers.ModelSerializer):
    """Foydalanuvchiga: fayllar ro'yxati faqat ruxsat berilganda chiqadi."""

    pattern = RequestPatternSerializer()
    files = serializers.SerializerMethodField()

    class Meta:
        model = DownloadRequest
        fields = ["id", "status", "created_at", "decided_at", "pattern", "files"]

    def get_files(self, obj: DownloadRequest) -> list[dict]:
        if obj.status != APPROVED:
            return []
        files = sorted(
            (f for f in obj.pattern.files.all() if f.kind == "download"),
            key=lambda f: (f.sort_order, f.id),
        )
        return DownloadFileSerializer(files, many=True).data  # type: ignore[return-value]


class AdminDownloadRequestSerializer(serializers.ModelSerializer):
    user = RequestUserSerializer()
    pattern = RequestPatternSerializer()
    decided_by = RequestUserSerializer(allow_null=True)

    class Meta:
        model = DownloadRequest
        fields = ["id", "status", "created_at", "decided_at", "user", "pattern", "decided_by"]
