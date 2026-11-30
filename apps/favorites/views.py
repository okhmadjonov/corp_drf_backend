"""Sevimlilar: faqat login qilgan foydalanuvchi. O'chirilgan yoki nofaol mahsulotlar
ro'yxatda ham, ID'lar ichida ham ko'rinmaydi."""
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog import services as catalog
from apps.catalog.serializers import ClothesCardSerializer, PatternCardSerializer
from apps.clothes.models import Clothes
from apps.favorites.models import FavoriteClothes, FavoritePattern
from apps.patterns.models import Pattern

FavoriteIds = inline_serializer("FavoriteIds", {
    "clothes_ids": serializers.ListField(child=serializers.IntegerField()),
    "pattern_ids": serializers.ListField(child=serializers.IntegerField()),
})


def _active(model, item_id: int) -> None:
    if not model.objects.filter(id=item_id, is_active=True).exists():
        raise NotFound("Topilmadi")


class FavoritesBase(APIView):
    permission_classes = [IsAuthenticated]


@extend_schema(tags=["favorites"], responses=FavoriteIds)
class FavoriteIdsView(FavoritesBase):
    def get(self, request):
        clothes = FavoriteClothes.objects.filter(
            user=request.user, clothes__is_deleted=False, clothes__is_active=True
        ).order_by("-created_at")
        patterns = FavoritePattern.objects.filter(
            user=request.user, pattern__is_deleted=False, pattern__is_active=True
        ).order_by("-created_at")
        return Response({
            "clothes_ids": list(clothes.values_list("clothes_id", flat=True)),
            "pattern_ids": list(patterns.values_list("pattern_id", flat=True)),
        })


@extend_schema(tags=["favorites"], responses=ClothesCardSerializer(many=True))
class FavoriteClothesListView(FavoritesBase):
    def get(self, request):
        rows = catalog.clothes_cards().filter(
            id__in=FavoriteClothes.objects.filter(user=request.user).values("clothes_id")
        )
        added = dict(
            FavoriteClothes.objects.filter(user=request.user).values_list("clothes_id", "created_at")
        )
        rows = sorted(rows, key=lambda c: added[c.id], reverse=True)  # oxirgi qo'shilgan birinchi
        return Response(ClothesCardSerializer(rows, many=True).data)


@extend_schema(tags=["favorites"], responses=PatternCardSerializer(many=True))
class FavoritePatternListView(FavoritesBase):
    def get(self, request):
        rows = catalog.pattern_cards().filter(
            id__in=FavoritePattern.objects.filter(user=request.user).values("pattern_id")
        )
        added = dict(
            FavoritePattern.objects.filter(user=request.user).values_list("pattern_id", "created_at")
        )
        rows = sorted(rows, key=lambda p: added[p.id], reverse=True)
        return Response(PatternCardSerializer(rows, many=True).data)


@extend_schema(tags=["favorites"], request=None, responses={204: None})
class FavoriteClothesView(FavoritesBase):
    def put(self, request, clothes_id: int):
        _active(Clothes, clothes_id)
        # takror qo'shilsa xato emas (FastAPI: ON CONFLICT DO NOTHING)
        FavoriteClothes.objects.bulk_create(
            [FavoriteClothes(user=request.user, clothes_id=clothes_id)], ignore_conflicts=True
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

    def delete(self, request, clothes_id: int):
        FavoriteClothes.objects.filter(user=request.user, clothes_id=clothes_id).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(tags=["favorites"], request=None, responses={204: None})
class FavoritePatternView(FavoritesBase):
    def put(self, request, pattern_id: int):
        _active(Pattern, pattern_id)
        FavoritePattern.objects.bulk_create(
            [FavoritePattern(user=request.user, pattern_id=pattern_id)], ignore_conflicts=True
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

    def delete(self, request, pattern_id: int):
        FavoritePattern.objects.filter(user=request.user, pattern_id=pattern_id).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
