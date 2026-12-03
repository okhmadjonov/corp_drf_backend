"""Pattern faylini yuklab olish: so'rov -> admin ruxsati -> yuklab olish."""
import pytest

from conftest import auth_header, image_bytes, upload

PDF = b"%PDF-1.4 andoza"


@pytest.fixture
def pattern_with_pdf(client, admin, make_pattern):
    p = make_pattern()
    img = upload(client, admin, image_bytes())
    pdf = upload(client, admin, PDF, "a.pdf")
    client.post(f"/admin/patterns/{p['id']}/files",
                {"url": img["url"], "kind": "preview", "file_type": "image"}, headers=admin)
    f = client.post(f"/admin/patterns/{p['id']}/files",
                    {"url": pdf["url"], "kind": "download", "file_type": "pdf"}, headers=admin).json()
    return {**p, "file_id": f["id"]}


def test_full_flow(client, admin, user, pattern_with_pdf):
    p = pattern_with_pdf
    assert client.post("/download-requests", {"pattern_id": p["id"]}).status_code == 401

    r = client.post("/download-requests", {"pattern_id": p["id"]}, headers=user)
    assert r.status_code == 201
    req = r.json()
    assert req["status"] == "pending" and req["files"] == []
    assert req["pattern"]["preview_thumb"].startswith("/media/thumbs/")

    # takroriy so'rov yangi yozuv yaratmaydi
    again = client.post("/download-requests", {"pattern_id": p["id"]}, headers=user)
    assert again.status_code == 200 and again.json()["id"] == req["id"]

    url = f"/download-requests/{req['id']}/files/{p['file_id']}"
    assert client.get(url, headers=user).status_code == 403  # hali ruxsat yo'q

    pending = client.get("/admin/download-requests?status=pending", headers=admin).json()
    assert pending["total"] == 1 and pending["items"][0]["user"]["login"] == "ali"

    ok = client.put(f"/admin/download-requests/{req['id']}", {"status": "approved"}, headers=admin)
    assert ok.status_code == 200 and ok.json()["decided_by"]["login"]

    mine = client.get("/download-requests", headers=user).json()
    assert mine[0]["status"] == "approved"
    assert mine[0]["files"] == [{"id": p["file_id"], "file_type": "pdf"}]

    file = client.get(url, headers=user)
    assert file.status_code == 200
    assert b"".join(file.streaming_content) == PDF
    assert "attachment" in file["Content-Disposition"]


def test_rejected_can_request_again_and_other_users_blocked(client, admin, user, pattern_with_pdf):
    p = pattern_with_pdf
    req = client.post("/download-requests", {"pattern_id": p["id"]}, headers=user).json()
    client.put(f"/admin/download-requests/{req['id']}", {"status": "rejected"}, headers=admin)
    assert client.get("/download-requests", headers=user).json()[0]["status"] == "rejected"

    again = client.post("/download-requests", {"pattern_id": p["id"]}, headers=user).json()
    assert again["status"] == "pending"

    client.put(f"/admin/download-requests/{req['id']}", {"status": "approved"}, headers=admin)
    # boshqa foydalanuvchi birovning so'rovi orqali yuklay olmaydi
    client.post("/auth/register", {"login": "vali", "password": "secret12", "full_name": "Vali"})
    other = auth_header(client, "vali", "secret12")
    url = f"/download-requests/{req['id']}/files/{p['file_id']}"
    assert client.get(url, headers=other).status_code == 404


def test_validation(client, admin, user, make_pattern):
    no_files = make_pattern(name="Faylsiz")
    assert client.post("/download-requests", {"pattern_id": no_files["id"]},
                       headers=user).status_code == 400
    assert client.post("/download-requests", {"pattern_id": 999999}, headers=user).status_code == 404
    assert client.get("/admin/download-requests", headers=user).status_code == 403
    assert client.put("/admin/download-requests/999999", {"status": "approved"},
                      headers=admin).status_code == 404
    assert client.put("/admin/download-requests/1", {"status": "pending"},
                      headers=admin).status_code == 422


def test_deleted_pattern_hides_request(client, admin, user, pattern_with_pdf):
    p = pattern_with_pdf
    client.post("/download-requests", {"pattern_id": p["id"]}, headers=user)
    client.delete(f"/admin/patterns/{p['id']}", headers=admin)
    assert client.get("/download-requests", headers=user).json() == []
    assert client.get("/admin/download-requests", headers=admin).json()["total"] == 0
