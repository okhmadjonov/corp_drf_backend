from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.response import Response

from apps.accounts.permissions import IsAdmin
from apps.clothes import services
from apps.clothes.models import ClothesImage, ClothingVariant
from apps.clothes.serializers import (
    ClothesInSerializer, ClothesSerializer, ImageInSerializer, ImageSerializer,
    VariantInSerializer, VariantSerializer,
)
from apps.core.pagination import Page, paginate
from apps.core.utils import validate
from apps.core.views import ChildViewSet

Q_PARAM = OpenApiParameter("q", OpenApiTypes.STR, description="nom bo'yicha qidiruv")


@extend_schema_view(
    list=extend_schema(parameters=[Q_PARAM]),
    create=extend_schema(request=ClothesInSerializer),
    update=extend_schema(request=ClothesInSerializer),
)
@extend_schema(tags=["admin: clothes"])
class ClothesViewSet(viewsets.GenericViewSet):
    permission_classes = [IsAdmin]
    serializer_class = ClothesSerializer
    pagination_class = Page
    lookup_value_regex = r"\d+"

    def list(self, request):
        qs = services.clothes_queryset().order_by("-id")
        if q := request.query_params.get("q"):
            qs = qs.filter(name__icontains=q)  # % va _ ni Django o'zi escape qiladi
        return paginate(self, qs, lambda rows: ClothesSerializer(rows, many=True).data)

    def create(self, request):
        item = services.create_clothes(request.user, validate(ClothesInSerializer, request.data))
        return Response(ClothesSerializer(item).data, status=status.HTTP_201_CREATED)

    def retrieve(self, request, pk: int):
        return Response(ClothesSerializer(services.get_clothes(pk)).data)

    def update(self, request, pk: int):
        item = services.update_clothes(request.user, pk, validate(ClothesInSerializer, request.data))
        return Response(ClothesSerializer(item).data)

    def destroy(self, request, pk: int):
        services.delete_clothes(request.user, pk)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema_view(
    create=extend_schema(request=VariantInSerializer),
    update=extend_schema(request=VariantInSerializer),
)
@extend_schema(tags=["admin: clothes"])
class VariantViewSet(ChildViewSet):
    model = ClothingVariant
    in_serializer = VariantInSerializer
    serializer_class = VariantSerializer
    parent_field = "clothes"
    get_parent = staticmethod(services.get_clothes)


@extend_schema_view(
    create=extend_schema(request=ImageInSerializer),
    update=extend_schema(request=ImageInSerializer),
)
@extend_schema(tags=["admin: clothes"])
class ImageViewSet(ChildViewSet):
    model = ClothesImage
    in_serializer = ImageInSerializer
    serializer_class = ImageSerializer
    parent_field = "clothes"
    get_parent = staticmethod(services.get_clothes)
    single_main = True
