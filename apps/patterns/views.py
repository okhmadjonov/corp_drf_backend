from django.http import FileResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdmin
from apps.core.exceptions import BadRequest
from apps.core.pagination import Page, paginate
from apps.core.storage import private_path
from apps.core.utils import validate
from apps.core.views import ChildViewSet
from apps.patterns import services
from apps.patterns.models import PatternFile
from apps.patterns.serializers import (
    FileInSerializer, FileSerializer, PatternInSerializer, PatternSerializer,
)

Q_PARAM = OpenApiParameter("q", OpenApiTypes.STR, description="nom bo'yicha qidiruv")


@extend_schema_view(
    list=extend_schema(parameters=[Q_PARAM]),
    create=extend_schema(request=PatternInSerializer),
    update=extend_schema(request=PatternInSerializer),
)
@extend_schema(tags=["admin: patterns"])
class PatternViewSet(viewsets.GenericViewSet):
    permission_classes = [IsAdmin]
    serializer_class = PatternSerializer
    pagination_class = Page
    lookup_value_regex = r"\d+"

    def list(self, request):
        qs = services.pattern_queryset().order_by("-id")
        if q := request.query_params.get("q"):
            qs = qs.filter(name__icontains=q)
        return paginate(self, qs, lambda rows: PatternSerializer(rows, many=True).data)

    def create(self, request):
        item = services.create_pattern(request.user, validate(PatternInSerializer, request.data))
        return Response(PatternSerializer(item).data, status=status.HTTP_201_CREATED)

    def retrieve(self, request, pk: int):
        return Response(PatternSerializer(services.get_pattern(pk)).data)

    def update(self, request, pk: int):
        item = services.update_pattern(request.user, pk, validate(PatternInSerializer, request.data))
        return Response(PatternSerializer(item).data)

    def destroy(self, request, pk: int):
        services.delete_pattern(request.user, pk)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema_view(
    create=extend_schema(request=FileInSerializer),
    update=extend_schema(request=FileInSerializer),
)
@extend_schema(tags=["admin: patterns"])
class FileViewSet(ChildViewSet):
    model = PatternFile
    in_serializer = FileInSerializer
    serializer_class = FileSerializer
    parent_field = "pattern"
    get_parent = staticmethod(services.get_pattern)
    single_main = True
    not_found = "Fayl topilmadi"


class FileContentView(APIView):
    """Yopiq PDF'ni faqat admin/operator ko'radi (brauzerda ochiladi)."""

    permission_classes = [IsAdmin]

    @extend_schema(tags=["admin: patterns"],
                   responses={(200, "application/pdf"): OpenApiResponse(OpenApiTypes.BINARY)})
    def get(self, request, pattern_id: int, file_id: int):
        f = services.get_file(pattern_id, file_id)
        if f.file_type != "pdf":
            raise BadRequest("Rasmlar /media orqali ochiq")
        response = FileResponse(
            private_path(f.url).open("rb"),
            content_type="application/pdf",
            as_attachment=False,  # inline: brauzerda ochiladi
            filename=f"pattern-{pattern_id}-{file_id}.pdf",
        )
        response["Cache-Control"] = "no-store"
        return response
