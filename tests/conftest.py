"""Testlar alohida test_<db> bazasida ishlaydi (pytest-django o'zi yaratadi va oxirida
o'chiradi); ish bazasiga tegmaydi.

Seed sessiya boshida BIR MARTA yoziladi (jins id=1.., super admin), har test esa
tranzaksiya ichida ishlaydi va oxirida bekor qilinadi. Yuklangan fayllar vaqtinchalik papkada."""
import io

import pytest
from django.conf import settings as django_settings
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient

from apps.core.management.commands.seed import seed
from apps.core.storage import ensure_dirs


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock():
        seed()


@pytest.fixture(autouse=True)
def _env(db, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "public"
    settings.PRIVATE_ROOT = tmp_path / "private"
    ensure_dirs()


@pytest.fixture
def client() -> APIClient:
    return APIClient()


def auth_header(client: APIClient, login: str, password: str) -> dict:
    r = client.post("/auth/login", {"login": login, "password": password})
    assert r.status_code == 200, r.content
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def admin(client) -> dict:
    return auth_header(client, django_settings.SUPERADMIN_LOGIN, django_settings.SUPERADMIN_PASSWORD)


@pytest.fixture
def user(client) -> dict:
    r = client.post("/auth/register",
                    {"login": "ali", "password": "secret12", "full_name": "Ali Valiyev"})
    assert r.status_code == 201, r.content
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def image_bytes(fmt: str = "PNG", size=(1200, 1600)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, (200, 30, 30)).save(buf, fmt)
    return buf.getvalue()


def post_file(client, headers, data: bytes, name: str = "f.bin"):
    return client.post("/admin/uploads", {"file": SimpleUploadedFile(name, data)},
                       format="multipart", headers=headers)


def upload(client, headers, data: bytes, name: str = "f.bin") -> dict:
    r = post_file(client, headers, data, name)
    assert r.status_code == 200, r.content
    return r.json()


@pytest.fixture
def make_clothes(client, admin):
    def _make(name="Palto", gender_id=1, season_id=1, **extra) -> dict:
        body = {"name": name, "gender_id": gender_id, "season_id": season_id, **extra}
        r = client.post("/admin/clothes", body, headers=admin)
        assert r.status_code == 201, r.content
        return r.json()
    return _make


@pytest.fixture
def make_pattern(client, admin):
    def _make(name="Ko'ylak andozasi", price="50000", **extra) -> dict:
        body = {"name": name, "price": price, "gender_id": 1, "season_id": 1, **extra}
        r = client.post("/admin/patterns", body, headers=admin)
        assert r.status_code == 201, r.content
        return r.json()
    return _make
