from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied

from apps.accounts.models import User
from apps.core.exceptions import BadRequest
from apps.downloads.models import APPROVED, PENDING, DownloadRequest
from apps.patterns.models import Pattern, PatternFile


def _with_relations(qs):
    return qs.select_related("user", "pattern", "decided_by").prefetch_related("pattern__files")


def alive_requests():
    """O'chirilgan yoki nofaol patternlarning so'rovlari ko'rinmaydi."""
    return _with_relations(
        DownloadRequest.objects.filter(pattern__is_deleted=False, pattern__is_active=True)
    )


def my_requests(user: User):
    return alive_requests().filter(user=user).order_by("-updated_at", "-id")


@transaction.atomic
def request_download(user: User, pattern_id: int) -> tuple[DownloadRequest, bool]:
    """So'rov yaratadi. Bor bo'lsa o'shani qaytaradi; rad etilgan bo'lsa qayta "pending" qiladi.
    Qaytaradi: (so'rov, yangi yaratildimi)."""
    if not Pattern.objects.filter(id=pattern_id, is_active=True).exists():
        raise NotFound("Pattern topilmadi")
    if not PatternFile.objects.filter(pattern_id=pattern_id, kind="download").exists():
        raise BadRequest("Bu patternda yuklab olinadigan fayl yo'q")

    item = (
        DownloadRequest.objects.select_for_update()
        .filter(user=user, pattern_id=pattern_id).first()
    )
    created = item is None
    if item is None:
        item = DownloadRequest.objects.create(
            user=user, pattern_id=pattern_id, created_by=user, updated_by=user
        )
    elif item.status not in (PENDING, APPROVED):
        item.status, item.decided_at, item.decided_by = PENDING, None, None
        item.updated_by = user
        item.save()
    return _with_relations(DownloadRequest.objects).get(id=item.id), created


@transaction.atomic
def decide(admin: User, pk: int, status: str) -> DownloadRequest:
    """Admin qarori: approved | rejected. Ruxsatni keyin bekor qilish ham mumkin (rejected)."""
    locked = DownloadRequest.objects.select_for_update().filter(id=pk).first()
    if not locked or not alive_requests().filter(id=pk).exists():
        raise NotFound("So'rov topilmadi")
    locked.status = status
    locked.decided_at = timezone.now()
    locked.decided_by = admin
    locked.updated_by = admin
    locked.save()
    return alive_requests().get(id=pk)


def approved_file(user: User, pk: int, file_id: int) -> PatternFile:
    """Faylni faqat so'rov egasi oladi va faqat ruxsat berilgan bo'lsa."""
    item = alive_requests().filter(id=pk, user=user).first()
    if not item:
        raise NotFound("So'rov topilmadi")
    if item.status != APPROVED:
        raise PermissionDenied("Yuklab olish uchun admin ruxsati kerak")
    f = PatternFile.objects.filter(id=file_id, pattern_id=item.pattern_id, kind="download").first()
    if not f:
        raise NotFound("Fayl topilmadi")
    return f
