from django.db import transaction
from rest_framework.exceptions import NotFound

from apps.accounts.models import Role, User
from apps.accounts.services import revoke_all_tokens
from apps.core.exceptions import BadRequest, Conflict


def _role(name: str) -> Role:
    role = Role.objects.filter(name=name).first()
    if not role:
        raise BadRequest("Rol topilmadi")
    return role


def get_user(user_id: int) -> User:
    user = User.objects.select_related("role").filter(id=user_id).first()
    if not user:
        raise NotFound("Foydalanuvchi topilmadi")
    return user


def _super_admin_count() -> int:
    return User.objects.filter(role__name="super_admin").count()


@transaction.atomic
def create_user(actor: User, data: dict) -> User:
    if User.objects.filter(login=data["login"]).exists():
        raise Conflict("Bu login band")
    user = User.objects.create_user(
        login=data["login"],
        password=data["password"],
        full_name=data["full_name"],
        role=_role(data["role"]),
        created_by=actor,
    )
    return get_user(user.id)


@transaction.atomic
def update_user(actor: User, user_id: int, data: dict) -> User:
    user = get_user(user_id)
    if data["role"] != user.role.name:
        if user.id == actor.id:
            raise BadRequest("O'z rolingizni o'zgartira olmaysiz")
        if user.role.name == "super_admin" and _super_admin_count() <= 1:
            raise BadRequest("Oxirgi super adminning rolini o'zgartirib bo'lmaydi")
        user.role = _role(data["role"])
    user.full_name = data["full_name"]
    user.updated_by = actor
    user.save()
    return get_user(user_id)


@transaction.atomic
def reset_password(actor: User, user_id: int, password: str) -> None:
    user = get_user(user_id)
    user.set_password(password)
    user.updated_by = actor
    user.save()
    revoke_all_tokens(user.id)  # eski sessiyalar tugatiladi


@transaction.atomic
def delete_user(actor: User, user_id: int) -> None:
    user = get_user(user_id)
    if user.id == actor.id:
        raise BadRequest("O'zingizni o'chira olmaysiz")
    if user.role.name == "super_admin" and _super_admin_count() <= 1:
        raise BadRequest("Oxirgi super adminni o'chirib bo'lmaydi")
    user.soft_delete(actor)
    revoke_all_tokens(user.id)
