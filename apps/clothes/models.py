from django.db import models

from apps.categories.models import Gender, Season, Tag
from apps.core.models import BaseModel, unique_alive


class Clothes(BaseModel):
    # Django o'zi yaratadi; annotatsiyalar faqat Pylance uchun
    gender_id: int
    season_id: int
    variants: "models.Manager[ClothingVariant]"
    images: "models.Manager[ClothesImage]"
    patterns: models.Manager  # apps.patterns.Pattern.clothes ning teskarisi

    name = models.CharField(max_length=200)
    slug = models.CharField(max_length=250)
    description = models.TextField(null=True, blank=True)
    brand = models.CharField(max_length=100, null=True, blank=True)
    material = models.CharField(max_length=100, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    views_count = models.IntegerField(default=0)
    gender = models.ForeignKey(Gender, on_delete=models.PROTECT, related_name="+")
    season = models.ForeignKey(Season, on_delete=models.PROTECT, related_name="+")
    # M2M jadval nomi FastAPI'dagidek: clothes_tags(clothes_id, tag_id)
    tags = models.ManyToManyField(Tag, db_table="clothes_tags", related_name="clothes", blank=True)

    class Meta:
        db_table = "clothes"
        constraints = [unique_alive("slug")]

    def __str__(self) -> str:
        return self.name


class ClothingVariant(BaseModel):
    clothes_id: int

    clothes = models.ForeignKey(Clothes, on_delete=models.CASCADE, related_name="variants")
    size = models.CharField(max_length=20)
    color = models.CharField(max_length=50)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    stock_quantity = models.IntegerField(default=0)
    sku = models.CharField(max_length=64)

    class Meta:
        db_table = "clothing_variants"
        ordering = ["id"]
        constraints = [unique_alive("sku")]


class ClothesImage(BaseModel):
    clothes_id: int

    clothes = models.ForeignKey(Clothes, on_delete=models.CASCADE, related_name="images")
    url = models.CharField(max_length=500)
    sort_order = models.IntegerField(default=0)
    is_main = models.BooleanField(default=False)

    class Meta:
        db_table = "clothes_images"
        ordering = ["id"]
