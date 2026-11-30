"""Sevimlilar: (user, mahsulot) juftligi — FastAPI'dagidek tarkibiy primary key, alohida id yo'q."""
from django.conf import settings
from django.db import models

from apps.clothes.models import Clothes
from apps.patterns.models import Pattern


class FavoriteClothes(models.Model):
    pk = models.CompositePrimaryKey("user", "clothes")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    clothes = models.ForeignKey(Clothes, on_delete=models.CASCADE, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "favorite_clothes"


class FavoritePattern(models.Model):
    pk = models.CompositePrimaryKey("user", "pattern")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    pattern = models.ForeignKey(Pattern, on_delete=models.CASCADE, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "favorite_patterns"
