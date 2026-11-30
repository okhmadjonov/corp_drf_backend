"""`python manage.py runserver` odatda 8000-portni oladi, lekin 8000 — sayt (corp_front).
Shu sabab backend uchun odatiy port 8001. Boshqa port kerak bo'lsa: runserver 8002."""
from django.contrib.staticfiles.management.commands.runserver import Command as BaseRunserver


class Command(BaseRunserver):
    default_port = "8001"
