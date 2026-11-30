from django.db import models

from apps.categories.models import Gender, Season, Tag
from apps.clothes.models import Clothes
from apps.core.models import BaseModel, unique_alive

KIND_CHOICES = [("preview", "preview"), ("download", "download")]
FILE_TYPE_CHOICES = [("image", "image"), ("pdf", "pdf")]


class Pattern(BaseModel):
    # Django o'zi yaratadi; annotatsiyalar faqat Pylance uchun
    gender_id: int
    season_id: int
    files: "models.Manager[PatternFile]"

    name = models.CharField(max_length=200)
    slug = models.CharField(max_length=250)
    description = models.TextField(null=True, blank=True)
    brand = models.CharField(max_length=100, null=True, blank=True)
    material = models.CharField(max_length=100, null=True, blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    is_active = models.BooleanField(default=True)
    views_count = models.IntegerField(default=0)
    gender = models.ForeignKey(Gender, on_delete=models.PROTECT, related_name="+")
    season = models.ForeignKey(Season, on_delete=models.PROTECT, related_name="+")
    tags = models.ManyToManyField(Tag, db_table="patterns_tags", related_name="patterns", blank=True)
    # kiyim <-> pattern bog'lanishi: clothes_patterns(pattern_id, clothes_id)
    clothes = models.ManyToManyField(
        Clothes, db_table="clothes_patterns", related_name="patterns", blank=True
    )

    class Meta:
        db_table = "patterns"
        constraints = [unique_alive("slug")]

    def __str__(self) -> str:
        return self.name


class PatternFile(BaseModel):
    pattern_id: int

    pattern = models.ForeignKey(Pattern, on_delete=models.CASCADE, related_name="files")
    url = models.CharField(max_length=500)
    kind = models.CharField(max_length=20, choices=KIND_CHOICES)            # preview | download
    file_type = models.CharField(max_length=20, choices=FILE_TYPE_CHOICES)  # image | pdf
    sort_order = models.IntegerField(default=0)
    is_main = models.BooleanField(default=False)

    class Meta:
        db_table = "pattern_files"
        ordering = ["id"]
