from rest_framework import serializers

from apps.accounts.models import User
from apps.accounts.serializers import PasswordField, RoleSerializer

ROLE_NAMES = ["super_admin", "operator", "user"]


class UserCreateSerializer(serializers.Serializer):
    login = serializers.CharField(min_length=3, max_length=100)
    password = PasswordField()
    full_name = serializers.CharField(min_length=2, max_length=150)
    role = serializers.ChoiceField(choices=ROLE_NAMES, default="operator")


class UserUpdateSerializer(serializers.Serializer):
    full_name = serializers.CharField(min_length=2, max_length=150)
    role = serializers.ChoiceField(choices=ROLE_NAMES)


class PasswordResetSerializer(serializers.Serializer):
    password = PasswordField()


class UserListParams(serializers.Serializer):
    role = serializers.ChoiceField(choices=ROLE_NAMES, required=False)
    q = serializers.CharField(required=False, allow_blank=True)


class AdminUserSerializer(serializers.ModelSerializer):
    role = RoleSerializer()

    class Meta:
        model = User
        fields = ["id", "login", "full_name", "role", "created_at"]
