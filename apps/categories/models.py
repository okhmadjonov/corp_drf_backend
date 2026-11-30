from django.db import models

from apps.core.models import BaseModel, unique_alive


class Gender(BaseModel):
    name = models.CharField(max_length=50)

    class Meta:
        db_table = "genders"
        ordering = ["id"]
        constraints = [unique_alive("name")]

    def __str__(self) -> str:
        return self.name


class Season(BaseModel):
    name = models.CharField(max_length=50)

    class Meta:
        db_table = "seasons"
        ordering = ["id"]
        constraints = [unique_alive("name")]

    def __str__(self) -> str:
        return self.name


class Tag(BaseModel):
    name = models.CharField(max_length=50)
    slug = models.CharField(max_length=80)

    class Meta:
        db_table = "tags"
        ordering = ["id"]
        constraints = [unique_alive("name"), unique_alive("slug")]

    def __str__(self) -> str:
        return self.name
