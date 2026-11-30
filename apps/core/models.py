from django.conf import settings
from django.db import models
from django.db.models import Q, UniqueConstraint
from django.utils import timezone
from typing import ClassVar


def unique_alive(*fields: str) -> UniqueConstraint:
    """Faqat o'chirilmagan qatorlar orasida unique (partial unique index).
    O'chirilgan yozuvning qiymati (login, slug, sku...) qayta ishlatilishi mumkin.
    FastAPI'dagi unique_alive() ning Django varianti."""
    return UniqueConstraint(
        fields=fields,
        condition=Q(is_deleted=False),
        name=f"uq_%(class)s_{'_'.join(fields)}_alive",
    )


def soft_delete_all(queryset: models.QuerySet, user=None) -> int:
    """Bir nechta qatorni birdaniga o'chirish (FastAPI'dagi soft_delete_children).
    Masalan: soft_delete_all(item.variants.all(), user)"""
    now = timezone.now()
    return queryset.update(is_deleted=True, deleted_at=now, deleted_by=user, updated_at=now)


class SoftDeleteQuerySet(models.QuerySet):
    def soft_delete(self, user=None) -> int:
        return soft_delete_all(self, user)


class AliveManager(models.Manager):
    """Model.objects -> faqat tirik (is_deleted=False) yozuvlar."""

    def get_queryset(self) -> SoftDeleteQuerySet:
        return SoftDeleteQuerySet(self.model, using=self._db).filter(is_deleted=False)


class BaseModel(models.Model):
    id: int  # Django o'zi yaratadi; annotatsiya faqat Pylance uchun

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)

    # related_name="+" -> User'da teskari bog'lanish yaratilmaydi (nom to'qnashuvi bo'lmasin)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )
    deleted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )

    # default: faqat tiriklar
    objects: ClassVar[AliveManager] = AliveManager()
    # o'chirilganlar ham
    all_objects: ClassVar[models.Manager] = models.Manager()

    class Meta:
        abstract = True

    def soft_delete(self, user=None) -> None:
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.deleted_by = user
        self.save(update_fields=["is_deleted",
                  "deleted_at", "deleted_by", "updated_at"])
