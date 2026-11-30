from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from apps.accounts.models import User
from apps.accounts.security import decode_access_token


class JWTAuthentication(BaseAuthentication):
    """Authorization: Bearer <access_token>
    Sarlavha yo'q -> mehmon (request.user = None). Token yaroqsiz -> 401."""

    keyword = "Bearer"

    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts or parts[0].lower() != self.keyword.lower().encode():
            return None
        if len(parts) != 2:
            raise AuthenticationFailed("Token yaroqsiz yoki muddati tugagan")

        payload = decode_access_token(parts[1].decode())
        if not payload:
            raise AuthenticationFailed("Token yaroqsiz yoki muddati tugagan")

        user = User.objects.select_related("role").filter(id=int(payload["sub"])).first()
        if not user:
            raise AuthenticationFailed("Foydalanuvchi topilmadi")
        return user, payload

    def authenticate_header(self, request):
        # shu bo'lgani uchun DRF 403 emas, 401 qaytaradi (front 401'da refresh qiladi)
        return self.keyword


class JWTAuthenticationScheme(OpenApiAuthenticationExtension):
    """Swagger'da "Authorize" tugmasi chiqishi uchun."""

    target_class = JWTAuthentication
    name = "BearerAuth"

    def get_security_definition(self, auto_schema):
        return {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}