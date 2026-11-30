from django.conf import settings
from rest_framework.permissions import BasePermission

from apps.accounts.models import ADMIN_ROLES


class IsAdmin(BasePermission):
    """super_admin yoki operator (FastAPI'dagi admin_only)."""

    message = "Ruxsat yo'q"

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.role.name in ADMIN_ROLES)


class IsSuperAdmin(BasePermission):
    message = "Ruxsat yo'q"

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.role.name == "super_admin")


class AllowedOrigin(BasePermission):
    """CSRF himoyasi (cookie endpoint'lari uchun): boshqa saytdan kelgan so'rov rad etiladi.
    Origin yo'q (curl, testlar) yoki o'zimiz (Swagger /docs) -> ruxsat."""

    message = "Ruxsat etilmagan manba"

    def has_permission(self, request, view):
        origin = request.headers.get("Origin")
        if not origin:
            return True
        own = f"{request.scheme}://{request.get_host()}"
        return origin == own or origin in settings.CORS_ALLOWED_ORIGINS