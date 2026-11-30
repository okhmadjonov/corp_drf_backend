from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from apps.accounts.models import RefreshToken
from apps.accounts.security import hash_token

SITE = "corp_site_rt"
ADMIN = "corp_admin_rt"


def _register(client, login="vali_user"):
    r = client.post("/auth/register",
                    {"login": login, "password": "secret12", "full_name": "Vali"})
    assert r.status_code == 201, r.content
    return r


def _refresh(client, raw: str | None = None, app: str = "site"):
    """raw berilsa, cookie qo'lda qo'yiladi (eski tokenni qayta yuborish uchun)."""
    name = ADMIN if app == "admin" else SITE
    if raw is not None:
        client.cookies.clear()
        client.cookies[name] = raw
    return client.post("/auth/refresh", headers={"X-App": app})


def test_register_sets_httponly_cookie_not_body(client):
    r = _register(client)
    assert set(r.json()) == {"access_token", "token_type"}  # refresh_token javobda yo'q
    cookie = r.cookies[SITE]
    assert cookie["httponly"] and cookie["path"] == "/auth" and cookie["samesite"] == "Lax"
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {r.json()['access_token']}"})
    assert me.json()["role"]["name"] == "user"


def test_register_duplicate_login_409(client, user):
    r = client.post("/auth/register",
                    {"login": "ali", "password": "secret12", "full_name": "Boshqa"})
    assert r.status_code == 409
    assert r.json() == {"detail": "Bu login band"}


def test_password_over_72_bytes_rejected(client):
    r = client.post("/auth/register",
                    {"login": "uzun", "password": "ў" * 40, "full_name": "Uzun"})
    assert r.status_code == 422
    assert "72" in r.json()["detail"][0]["msg"]


def test_wrong_password_401(client, user):
    r = client.post("/auth/login", {"login": "ali", "password": "xato-parol"})
    assert r.status_code == 401


def test_no_token_401(client):
    r = client.get("/auth/me")
    assert r.status_code == 401
    assert r.json() == {"detail": "Avtorizatsiya talab qilinadi"}


def test_bad_token_401(client):
    assert client.get("/auth/me", headers={"Authorization": "Bearer xato"}).status_code == 401


def test_stale_bearer_does_not_break_login(client, user):
    r = client.post("/auth/login", {"login": "ali", "password": "secret12"},
                    headers={"Authorization": "Bearer eskirgan"})
    assert r.status_code == 200


def test_refresh_uses_cookie_and_rotates(client):
    _register(client)
    old = client.cookies[SITE].value
    r = _refresh(client)
    assert r.status_code == 200 and r.json()["access_token"]
    assert client.cookies[SITE].value != old  # rotation: yangi cookie


def test_refresh_without_cookie_401(client):
    assert _refresh(client).status_code == 401


def test_parallel_refresh_within_grace_keeps_session(client):
    """Ikki tab / StrictMode: ikkalasi eski cookie bilan keladi."""
    _register(client)
    old = client.cookies[SITE].value
    assert _refresh(client).status_code == 200
    new = client.cookies[SITE].value
    second = _refresh(client, old)  # ikkinchi so'rov eski cookie bilan
    assert second.status_code == 200 and second.json()["access_token"]
    assert SITE not in second.cookies  # yangi cookie berilmaydi
    assert _refresh(client, new).status_code == 200  # sessiya tirik


def test_reuse_after_grace_revokes_all(client):
    _register(client)
    old = client.cookies[SITE].value
    _refresh(client)
    new = client.cookies[SITE].value
    past = timezone.now() - timedelta(minutes=1)  # rotation 1 daqiqa oldin bo'lgandek
    RefreshToken.objects.filter(token_hash=hash_token(old)).update(revoked_at=past, rotated_at=past)
    assert _refresh(client, old).status_code == 401  # o'g'irlik belgisi
    assert _refresh(client, new).status_code == 401  # hamma sessiya yopildi


def test_logout_revokes_and_clears_cookie(client):
    _register(client)
    raw = client.cookies[SITE].value
    r = client.post("/auth/logout")
    assert r.status_code == 204
    assert r.cookies[SITE].value == "" and r.cookies[SITE]["max-age"] == 0  # brauzer o'chiradi
    # logout qilingan token grace ichida ham qayta ishlamaydi
    assert _refresh(client, raw).status_code == 401


def test_admin_and_site_cookies_are_separate(client):
    r = client.post("/auth/login",
                    {"login": settings.SUPERADMIN_LOGIN, "password": settings.SUPERADMIN_PASSWORD},
                    headers={"X-App": "admin"})
    assert r.status_code == 200
    assert ADMIN in client.cookies and SITE not in client.cookies
    assert _refresh(client, app="site").status_code == 401  # sayt admin sessiyasini ko'rmaydi
    assert _refresh(client, app="admin").status_code == 200


def test_regular_user_cannot_login_to_admin(client, user):
    client.cookies.clear()
    r = client.post("/auth/login", {"login": "ali", "password": "secret12"},
                    headers={"X-App": "admin"})
    assert r.status_code == 403
    assert ADMIN not in client.cookies


def test_foreign_origin_blocked(client, user):
    r = client.post("/auth/refresh", headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    ok = client.post("/auth/refresh", headers={"Origin": "http://localhost:8000"})
    assert ok.status_code == 200


def test_cors_allows_credentials_for_frontends(client):
    r = client.options("/auth/refresh", headers={
        "Origin": "http://localhost:5000",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "x-app",
    })
    assert r.headers["access-control-allow-origin"] == "http://localhost:5000"
    assert r.headers["access-control-allow-credentials"] == "true"
