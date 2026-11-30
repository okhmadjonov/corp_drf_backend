"""Jins, fasl, teg: hamma ko'radi, faqat admin o'zgartiradi.
FastAPI'dagi make_crud_router() o'rniga bitta umumiy ViewSet."""
from typing import cast

from django.db import transaction
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.accounts.permissions import IsAdmin
from apps.categories.models import Gender, Season, Tag
from apps.categories.serializers import (
    GenderSerializer, NameInSerializer, SeasonSerializer, TagSerializer,
)
from apps.categories.services import ensure_unused
from apps.core.models import BaseModel
from apps.core.utils import unique_slug, validate


class CategoryViewSet(viewsets.ModelViewSet):
    http_method_names = ["get", "post", "put", "delete"]
    lookup_value_regex = r"\d+"
    pagination_class = None   # oddiy ro'yxat, Page emas
    model: type[BaseModel]
    usage_field = ""          # Clothes/Pattern'dagi maydon: ensure_unused() uchun

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        return [IsAdmin()]

    def get_queryset(self):
        return self.model.objects.all()

    def get_item(self) -> BaseModel:
        return cast(BaseModel, self.get_object())  # tirik bo'lmasa -> 404

    def prepare_create(self, data: dict) -> dict:
        return data

    def prepare_update(self, data: dict) -> dict:
        return data

    @transaction.atomic  # unique buzilsa faqat shu amal bekor bo'ladi (-> 409)
    def create(self, request, *args, **kwargs):
        data = self.prepare_create(validate(NameInSerializer, request.data))
        item = self.model.objects.create(**data, created_by=request.user)
        return Response(self.get_serializer(item).data, status=status.HTTP_201_CREATED)

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        item = self.get_item()
        for key, value in self.prepare_update(validate(NameInSerializer, request.data)).items():
            setattr(item, key, value)
        item.updated_by = request.user
        item.save()
        return Response(self.get_serializer(item).data)

    def destroy(self, request, *args, **kwargs):
        item = self.get_item()  # avval 404, keyin 409
        ensure_unused(self.usage_field, item.pk)
        item.soft_delete(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


_schema = extend_schema_view(
    create=extend_schema(request=NameInSerializer),
    update=extend_schema(request=NameInSerializer),
)


@_schema
@extend_schema(tags=["genders"])
class GenderViewSet(CategoryViewSet):
    model = Gender
    serializer_class = GenderSerializer
    usage_field = "gender"


@_schema
@extend_schema(tags=["seasons"])
class SeasonViewSet(CategoryViewSet):
    model = Season
    serializer_class = SeasonSerializer
    usage_field = "season"


@_schema
@extend_schema(tags=["tags"])
class TagViewSet(CategoryViewSet):
    model = Tag
    serializer_class = TagSerializer
    usage_field = "tags"

    # slug faqat yaratishda beriladi: nom o'zgarsa ham ?tag=... havolalari buzilmaydi
    def prepare_create(self, data: dict) -> dict:
        return {"name": data["name"], "slug": unique_slug(Tag, data["name"])}
