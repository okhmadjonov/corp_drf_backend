"""Foydalanuvchilarni boshqarish: faqat super_admin."""
from django.db.models import Q
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.models import User
from apps.accounts.permissions import IsSuperAdmin
from apps.core.pagination import Page, paginate
from apps.core.utils import validate
from apps.users import services
from apps.users.serializers import (
    AdminUserSerializer, PasswordResetSerializer, UserCreateSerializer, UserListParams,
    UserUpdateSerializer,
)


@extend_schema_view(
    list=extend_schema(parameters=[UserListParams]),
    create=extend_schema(request=UserCreateSerializer),
    update=extend_schema(request=UserUpdateSerializer),
    reset_password=extend_schema(request=PasswordResetSerializer, responses={204: None}),
)
@extend_schema(tags=["admin: users"])
class UserViewSet(viewsets.GenericViewSet):
    permission_classes = [IsSuperAdmin]
    serializer_class = AdminUserSerializer
    pagination_class = Page
    lookup_value_regex = r"\d+"

    def list(self, request):
        params = validate(UserListParams, request.query_params)
        qs = User.objects.select_related("role").order_by("-id")
        if params.get("q"):
            qs = qs.filter(Q(login__icontains=params["q"]) | Q(full_name__icontains=params["q"]))
        if params.get("role"):
            qs = qs.filter(role__name=params["role"])
        return paginate(self, qs, lambda rows: AdminUserSerializer(rows, many=True).data)

    def create(self, request):
        user = services.create_user(request.user, validate(UserCreateSerializer, request.data))
        return Response(AdminUserSerializer(user).data, status=status.HTTP_201_CREATED)

    def retrieve(self, request, pk: int):
        return Response(AdminUserSerializer(services.get_user(pk)).data)

    def update(self, request, pk: int):
        user = services.update_user(request.user, pk, validate(UserUpdateSerializer, request.data))
        return Response(AdminUserSerializer(user).data)

    def destroy(self, request, pk: int):
        services.delete_user(request.user, pk)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"], url_path="reset-password")
    def reset_password(self, request, pk: int):
        data = validate(PasswordResetSerializer, request.data)
        services.reset_password(request.user, pk, data["password"])
        return Response(status=status.HTTP_204_NO_CONTENT)
