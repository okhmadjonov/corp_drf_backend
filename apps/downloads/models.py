"""Pattern fayllarini yuklab olish uchun so'rovlar.

Foydalanuvchi so'rov yuboradi -> admin ruxsat beradi yoki rad etadi.
Ruxsat berilgach, foydalanuvchi o'sha patternning "download" fayllarini doim yuklay oladi
(boshqa patternlarga bu ruxsat tegishli emas)."""
from django.conf import settings
from django.db import models

from apps.core.models import BaseModel, unique_alive
from apps.patterns.models import Pattern

PENDING, APPROVED, REJECTED = "pending", "approved", "rejected"
STATUS_CHOICES = [(PENDING, PENDING), (APPROVED, APPROVED), (REJECTED, REJECTED)]


class DownloadRequest(BaseModel):
    # Django o'zi yaratadi; annotatsiyalar faqat Pylance uchun
    user_id: int
    pattern_id: int
    decided_by_id: int | None

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    pattern = models.ForeignKey(Pattern, on_delete=models.CASCADE, related_name="+")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PENDING)
    decided_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )

    class Meta:
        db_table = "download_requests"
        # bitta foydalanuvchi + bitta pattern = bitta so'rov
        constraints = [unique_alive("user", "pattern")]
