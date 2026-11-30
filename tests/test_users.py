from conftest import auth_header


def test_super_admin_manages_users(client, admin):
    r = client.post("/admin/users",
                    {"login": "op1", "password": "secret12", "full_name": "Operator"}, headers=admin)
    assert r.status_code == 201 and r.json()["role"]["name"] == "operator"
    assert set(r.json()) == {"id", "login", "full_name", "role", "created_at"}
    op = auth_header(client, "op1", "secret12")
    # operator katalogni boshqaradi, lekin foydalanuvchilarni emas
    assert client.get("/admin/clothes", headers=op).status_code == 200
    assert client.get("/admin/users", headers=op).status_code == 403


def test_list_filters(client, admin):
    client.post("/auth/register", {"login": "vali", "password": "secret12", "full_name": "Vali"})
    assert client.get("/admin/users?role=user", headers=admin).json()["total"] == 1
    assert client.get("/admin/users?q=VAL", headers=admin).json()["items"][0]["login"] == "vali"
    assert client.get("/admin/users?role=bad", headers=admin).status_code == 422


def test_last_super_admin_protected(client, admin):
    me = client.get("/auth/me", headers=admin).json()
    assert client.delete(f"/admin/users/{me['id']}", headers=admin).status_code == 400
    r = client.put(f"/admin/users/{me['id']}", {"full_name": "Xx", "role": "operator"}, headers=admin)
    assert r.status_code == 400


def test_update_user_role(client, admin):
    u = client.post("/admin/users",
                    {"login": "op2", "password": "secret12", "full_name": "Op"}, headers=admin).json()
    r = client.put(f"/admin/users/{u['id']}", {"full_name": "Super Op", "role": "super_admin"},
                   headers=admin)
    assert r.status_code == 200
    assert r.json()["full_name"] == "Super Op" and r.json()["role"]["name"] == "super_admin"


def test_deleted_user_login_reusable(client, admin):
    u = client.post("/admin/users",
                    {"login": "temp", "password": "secret12", "full_name": "Temp"}, headers=admin).json()
    assert client.delete(f"/admin/users/{u['id']}", headers=admin).status_code == 204
    assert client.post("/auth/login", {"login": "temp", "password": "secret12"}).status_code == 401
    r = client.post("/auth/register", {"login": "temp", "password": "secret12", "full_name": "Yangi"})
    assert r.status_code == 201


def test_reset_password_ends_sessions(client, admin):
    t = client.post("/auth/register",
                    {"login": "u1_user", "password": "secret12", "full_name": "Uu"}).json()
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {t['access_token']}"}).json()
    r = client.post(f"/admin/users/{me['id']}/reset-password", {"password": "yangi-parol"},
                    headers=admin)
    assert r.status_code == 204
    # foydalanuvchining refresh cookie'si endi ishlamaydi
    assert client.post("/auth/refresh").status_code == 401
    assert client.post("/auth/login", {"login": "u1_user", "password": "yangi-parol"}).status_code == 200


def test_user_search_escapes_wildcards(client, admin):
    assert client.get("/admin/users", {"q": "%"}, headers=admin).json()["total"] == 0
