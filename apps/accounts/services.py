"""Auth mantiqi (FastAPI'dagi auth/service.py).
Refresh token: bazada faqat hash, har ishlatilganda almashtiriladi (rotation)."""
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import RefreshToken, User
from apps.accounts.security import create_access_token, generate_refresh_token, hash_token

# Ikki tab (yoki React StrictMode) bir vaqtda refresh qilsa, ikkinchisi eski cookie
# bilan keladi. Shu vaqt ichida bunga o'g'irlik deb qaralmaydi: faqat access token
# beriladi (yangi cookie'ni brauzer birinchi javobdan allaqachon olgan).
REUSE_GRACE = timedelta(seconds=settings.REFRESH_GRACE_SECONDS)


def access_payload(user: User) -> dict:
    return {"access_token": create_access_token(user), "token_type": "bearer"}


def authenticate(login: str, password: str) -> User | None:
    user = User.objects.select_related("role").filter(login=login).first()
    if not user or not user.check_password(password):
        return None
    return user


def issue_tokens(user: User, user_agent: str | None, ip: str | None) -> tuple[dict, str]:
    """(javob uchun access token, cookie'ga yoziladigan refresh token)"""
    now = timezone.now()
    RefreshToken.objects.filter(user=user, expires_at__lte=now).delete()
    raw = generate_refresh_token()
    RefreshToken.objects.create(
        user=user,
        token_hash=hash_token(raw),
        expires_at=now + settings.REFRESH_TOKEN_LIFETIME,
        user_agent=(user_agent or "")[:255] or None,
        ip=ip,
    )
    return access_payload(user), raw


def revoke_all_tokens(user_id: int) -> None:
    RefreshToken.objects.filter(user_id=user_id, revoked_at__isnull=True).update(
        revoked_at=timezone.now()
    )


def _active_user(user_id: int) -> User | None:
    return User.objects.select_related("role").filter(id=user_id).first()


def _has_active_successor(token: RefreshToken) -> bool:
    """Rotation'dan keyin yaratilgan token hali tirikmi (logout/parol tiklash bo'lmaganmi)."""
    return (
        RefreshToken.objects.filter(
            user_id=token.user_id,
            revoked_at__isnull=True,
            created_at__gte=token.created_at,
        )
        .exclude(id=token.id)
        .exists()
    )


@transaction.atomic
def refresh_tokens(raw: str, user_agent: str | None, ip: str | None) -> tuple[dict, str | None] | None:
    """None -> sessiya yaroqsiz. (access, None) -> grace: yangi cookie berilmaydi."""
    # select_for_update: bir vaqtda kelgan ikki so'rov navbat bilan ishlaydi
    token = (
        RefreshToken.objects.select_for_update()
        .filter(token_hash=hash_token(raw))
        .first()
    )
    now = timezone.now()
    if not token or token.expires_at <= now:
        return None

    if token.revoked_at:
        if not token.rotated_at:
            return None  # logout, parol tiklash yoki o'chirish orqali bekor qilingan
        if now - token.rotated_at <= REUSE_GRACE and _has_active_successor(token):
            user = _active_user(token.user_id)
            return (access_payload(user), None) if user else None
        # Almashtirilgan token kechikib qayta keldi -> ehtimol o'g'irlangan.
        revoke_all_tokens(token.user_id)
        return None

    user = _active_user(token.user_id)
    if not user:
        return None
    token.revoked_at = token.rotated_at = now  # rotation
    token.save(update_fields=["revoked_at", "rotated_at"])
    return issue_tokens(user, user_agent, ip)


def revoke_token(raw: str) -> None:
    RefreshToken.objects.filter(token_hash=hash_token(raw), revoked_at__isnull=True).update(
        revoked_at=timezone.now()
    )