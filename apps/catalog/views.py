"""Ommaviy katalog: mehmon ro'yxatlarni ko'radi, batafsil sahifa uchun login kerak."""
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog import services
from apps.catalog.serializers import (
    CatalogParams, ClothesCardSerializer, ClothesDetailSerializer, PatternCardSerializer,
    PatternDetailSerializer,
)
from apps.core.pagination import PageParams, paginate
from apps.core.utils import validate


@extend_schema(tags=["catalog"], parameters=[CatalogParams, PageParams],
               responses=ClothesCardSerializer(many=True))
class ClothesListView(APIView):
    def get(self, request):
        params = validate(CatalogParams, request.query_params)
        qs = services.apply_filters(services.clothes_cards(), params)
        return paginate(self, qs, lambda rows: ClothesCardSerializer(rows, many=True).data)


@extend_schema(tags=["catalog"], responses=ClothesDetailSerializer)
class ClothesDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug: str):
        return Response(ClothesDetailSerializer(services.clothes_detail(slug)).data)


@extend_schema(tags=["catalog"], parameters=[CatalogParams, PageParams],
               responses=PatternCardSerializer(many=True))
class PatternListView(APIView):
    def get(self, request):
        params = validate(CatalogParams, request.query_params)
        qs = services.apply_filters(services.pattern_cards(), params)
        return paginate(self, qs, lambda rows: PatternCardSerializer(rows, many=True).data)


@extend_schema(tags=["catalog"], responses=PatternDetailSerializer)
class PatternDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug: str):
        return Response(PatternDetailSerializer(services.pattern_detail(slug)).data)
