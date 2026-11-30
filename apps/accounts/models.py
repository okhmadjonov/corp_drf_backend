from django.contrib.auth.base_user import AbstractBaseUser
from django.db import models
from typing import ClassVar
from apps.core.models import AliveManager, BaseModel, unique_alive

ADMIN_ROLES = ("super_admin", "operator")


class Role(BaseModel):
    name = models.CharField(max_length=50)
    description = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        db_table = "roles"
        constraints = [unique_alive("name")]

    def __str__(self) -> str:
        return self.name


class UserManager(AliveManager):
    def create_user(self, login: str, password: str, full_name: str, role: Role, **extra):
        user = self.model(login=login, full_name=full_name, role=role, **extra)
        user.set_password(password)
        user.save()
        return user


class User(AbstractBaseUser, BaseModel):
    # AbstractBaseUser beradi: password (hash), last_login, set_password(), check_password()
    role_id: int  # Django o'zi yaratadi; annotatsiya faqat Pylance uchun

    login = models.CharField(max_length=100)
    full_name = models.CharField(max_length=150)
    role = models.ForeignKey(
        Role, on_delete=models.PROTECT, related_name="users")

    USERNAME_FIELD = "login"
    REQUIRED_FIELDS = ["full_name"]

    objects: ClassVar[UserManager] = UserManager()

    class Meta:
        db_table = "users"
        constraints = [unique_alive("login")]

    def __str__(self) -> str:
        return self.login

    @property
    def is_admin(self) -> bool:
        return self.role.name in ADMIN_ROLES


class RefreshToken(models.Model):
    # Django bu atributlarni o'zi yaratadi; annotatsiya faqat Pylance uchun
    id: int
    user_id: int

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="refresh_tokens")
    token_hash = models.CharField(max_length=255, unique=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    # rotation tufayli almashtirilgan vaqt (logout/parol tiklashdan farqlash uchun)
    rotated_at = models.DateTimeField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, null=True, blank=True)
    ip = models.CharField(max_length=45, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "refresh_tokens"
