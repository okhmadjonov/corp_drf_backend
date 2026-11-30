from rest_framework import serializers

from apps.accounts.models import Role, User


def _bcrypt_limit(value: str) -> str:
    # FastAPI (bcrypt) bilan bir xil cheklov: 72 BAYT (ʻ, ў kabi harflar 2-3 bayt)
    if len(value.encode("utf-8")) > 72:
        raise serializers.ValidationError("Parol juda uzun (72 baytdan oshmasin)")
    return value


class PasswordField(serializers.CharField):
    def __init__(self, **kwargs):
        kwargs.setdefault("min_length", 6)
        kwargs.setdefault("max_length", 72)
        kwargs.setdefault("trim_whitespace", False)  # paroldagi bo'shliqlar ham parol
        kwargs.setdefault("write_only", True)
        super().__init__(**kwargs)
        self.validators.append(_bcrypt_limit)


class LoginSerializer(serializers.Serializer):
    login = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False, write_only=True)


class RegisterSerializer(serializers.Serializer):
    login = serializers.CharField(min_length=3, max_length=100)
    password = PasswordField()
    full_name = serializers.CharField(min_length=2, max_length=150)


class TokenSerializer(serializers.Serializer):
    """Refresh token javobda emas — u httpOnly cookie'da keladi."""

    access_token = serializers.CharField()
    token_type = serializers.CharField(default="bearer")


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ["id", "name"]


class UserSerializer(serializers.ModelSerializer):
    role = RoleSerializer()

    class Meta:
        model = User
        fields = ["id", "login", "full_name", "role"]