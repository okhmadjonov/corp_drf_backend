from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import Role, User
from apps.categories.models import Gender, Season

ROLES = {
    "super_admin": "Barcha huquqlarga ega",
    "operator": "Katalogni boshqaradi",
    "user": "Oddiy foydalanuvchi",
}
GENDERS = ["Ayollar", "Erkaklar", "Bolalar"]
SEASONS = ["Kuz", "Qish", "Bahor", "Yoz"]


def seed() -> None:
    """Qayta ishga tushirsa ham xavfsiz: borlariga tegmaydi."""
    with transaction.atomic():
        for name, description in ROLES.items():
            Role.objects.get_or_create(name=name, defaults={"description": description})
        for name in GENDERS:
            Gender.objects.get_or_create(name=name)
        for name in SEASONS:
            Season.objects.get_or_create(name=name)

        if not User.objects.filter(login=settings.SUPERADMIN_LOGIN).exists():
            User.objects.create_user(
                login=settings.SUPERADMIN_LOGIN,
                password=settings.SUPERADMIN_PASSWORD,
                full_name=settings.SUPERADMIN_FULL_NAME,
                role=Role.objects.get(name="super_admin"),
            )


class Command(BaseCommand):
    help = "Boshlang'ich ma'lumotlar: rollar, jinslar, fasllar, super admin"

    def handle(self, *args, **options):
        seed()
        self.stdout.write(self.style.SUCCESS("Seed tugadi."))
