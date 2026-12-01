"""Auth: access token javobda (frontend uni faqat xotirada saqlaydi),
refresh token esa httpOnly cookie'da (JavaScript o'qiy olmaydi).

Admin panel va sayt bitta domen (localhost) da turgani uchun cookie'lar portga
qarab ajralmaydi — shu sabab har ilova `X-App` sarlavhasini yuboradi va o'z
nomli cookie'sini oladi: admin -> corp_admin_rt, sayt -> corp_site_rt.
"""
from django.conf import settings
from django.db import transaction
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts import services
from apps.accounts.models import ADMIN_ROLES, Role, User
from apps.accounts.permissions import AllowedOrigin
from apps.accounts.serializers import (
    LoginSerializer, RegisterSerializer, TokenSerializer, UserSerializer,
)
from apps.core.exceptions import Conflict
from apps.core.utils import validate

COOKIE_PATH = "/auth"  # cookie faqat /auth/* so'rovlariga yuboriladi

X_APP = OpenApiParameter(
    "X-App", str, OpenApiParameter.HEADER, enum=["admin", "site"],
    description="Qaysi ilova: admin -> corp_admin_rt cookie, site -> corp_site_rt",
)


def get_app(request) -> str:
    return "admin" if request.headers.get("X-App") == "admin" else "site"


def cookie_name(request) -> str:
    return f"corp_{get_app(request)}_rt"


def set_refresh_cookie(response: Response, request, raw: str) -> None:
    response.set_cookie(
        cookie_name(request), raw,
        max_age=int(settings.REFRESH_TOKEN_LIFETIME.total_seconds()),
        path=COOKIE_PATH,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )


def clear_refresh_cookie(response: Response, request) -> None:
    # delete_cookie() bilan bir xil: bo'sh qiymat + max_age=0 (brauzer o'chiradi).
    # Atributlar (path, samesite, secure) o'rnatilgandagi bilan bir xil bo'lishi shart.
    response.set_cookie(
        cookie_name(request), "",
        max_age=0,
        expires="Thu, 01 Jan 1970 00:00:00 GMT",
        path=COOKIE_PATH,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )


def client_info(request) -> tuple[str | None, str | None]:
    ip = request.META.get("REMOTE_ADDR")
    if settings.BEHIND_PROXY:  # Nginx orqasida REMOTE_ADDR har doim 127.0.0.1
        ip = request.headers.get("X-Real-IP") or ip
    return request.headers.get("User-Agent"), ip


def start_session(request, user: User, status_code: int = status.HTTP_200_OK) -> Response:
    access, raw = services.issue_tokens(user, *client_info(request))
    response = Response(access, status=status_code)
    set_refresh_cookie(response, request, raw)
    return response


class CookieAuthView(APIView):
    """login/register/refresh/logout: Bearer tekshirilmaydi (eskirgan access token
    login'ga xalaqit bermasin), faqat Origin tekshiriladi."""

    authentication_classes = []
    permission_classes = [AllowedOrigin]

    def get_authenticate_header(self, request):
        # authentication_classes bo'sh bo'lsa DRF 401 ni 403 ga aylantiradi -> 401 qolsin
        return "Bearer"


class LoginView(CookieAuthView):
    @extend_schema(tags=["auth"], request=LoginSerializer, responses=TokenSerializer,
                   parameters=[X_APP])
    def post(self, request):
        data = validate(LoginSerializer, request.data)
        user = services.authenticate(data["login"], data["password"])
        if not user:
            raise AuthenticationFailed("Login yoki parol noto'g'ri")
        if get_app(request) == "admin" and user.role.name not in ADMIN_ROLES:
            raise PermissionDenied("Sizda admin panelga kirish huquqi yo'q")
        return start_session(request, user)


class RegisterView(CookieAuthView):
    @extend_schema(tags=["auth"], request=RegisterSerializer, responses={201: TokenSerializer},
                   parameters=[X_APP])
    def post(self, request):
        data = validate(RegisterSerializer, request.data)
        if User.objects.filter(login=data["login"]).exists():
            raise Conflict("Bu login band")
        with transaction.atomic():  # bir vaqtda ikki so'rov -> IntegrityError -> 409
            user = User.objects.create_user(
                login=data["login"],
                password=data["password"],
                full_name=data["full_name"],
                role=Role.objects.get(name="user"),
            )
        return start_session(request, user, status.HTTP_201_CREATED)


class RefreshView(CookieAuthView):
    @extend_schema(tags=["auth"], request=None, responses=TokenSerializer, parameters=[X_APP])
    def post(self, request):
        raw = request.COOKIES.get(cookie_name(request))
        issued = services.refresh_tokens(raw, *client_info(request)) if raw else None
        if not issued:
            # yaroqsiz cookie brauzerda qolib ketmasin
            response = Response({"detail": "Sessiya tugagan"}, status=status.HTTP_401_UNAUTHORIZED)
            clear_refresh_cookie(response, request)
            return response
        access, new_raw = issued
        response = Response(access)
        if new_raw:  # grace holatida yangi cookie berilmaydi (brauzerda allaqachon bor)
            set_refresh_cookie(response, request, new_raw)
        return response


class LogoutView(CookieAuthView):
    @extend_schema(tags=["auth"], request=None, responses={204: None}, parameters=[X_APP])
    def post(self, request):
        raw = request.COOKIES.get(cookie_name(request))
        if raw:
            services.revoke_token(raw)
        response = Response(status=status.HTTP_204_NO_CONTENT)
        clear_refresh_cookie(response, request)
        return response


class MeView(APIView):
    permission_classes = [AllowedOrigin, IsAuthenticated]

    @extend_schema(tags=["auth"], responses=UserSerializer)
    def get(self, request):
        return Response(UserSerializer(request.user).data)