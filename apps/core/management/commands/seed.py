from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import Role, User

ROLES = {
    "super_admin": "Barcha huquqlarga ega",
    "operator": "Katalogni boshqaradi",
    "user": "Oddiy foydalanuvchi",
}


class Command(BaseCommand):
    help = "Boshlang'ich ma'lumotlar: rollar, super admin (keyin: jinslar, fasllar)"

    @transaction.atomic
    def handle(self, *args, **options):
        for name, description in ROLES.items():
            Role.objects.get_or_create(name=name, defaults={"description": description})

        if not User.objects.filter(login=settings.SUPERADMIN_LOGIN).exists():
            User.objects.create_user(
                login=settings.SUPERADMIN_LOGIN,
                password=settings.SUPERADMIN_PASSWORD,
                full_name=settings.SUPERADMIN_FULL_NAME,
                role=Role.objects.get(name="super_admin"),
            )

        self.stdout.write(self.style.SUCCESS("Seed tugadi."))