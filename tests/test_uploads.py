from conftest import image_bytes, post_file, upload


def test_image_upload_creates_thumbnail(client, admin):
    res = upload(client, admin, image_bytes("JPEG"))
    assert res["file_type"] == "image" and res["url"].endswith(".jpg")
    assert res["thumb_url"].startswith("/media/thumbs/")
    r = client.get(res["url"])
    assert r.status_code == 200
    thumb = client.get(res["thumb_url"])
    assert thumb.status_code == 200 and thumb.headers["content-type"] == "image/webp"


def test_fake_and_corrupt_files_rejected(client, admin):
    r = post_file(client, admin, b"not an image", "x.png")
    assert r.status_code == 400
    broken = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100  # sarlavha to'g'ri, ichi buzuq
    r = post_file(client, admin, broken, "x.png")
    assert r.status_code == 400 and r.json() == {"detail": "Rasm fayli buzilgan"}


def test_too_large_413(client, admin, settings):
    settings.MAX_IMAGE_MB = 0
    assert post_file(client, admin, image_bytes(), "a.png").status_code == 413


def test_missing_file_422(client, admin):
    r = client.post("/admin/uploads", {}, format="multipart", headers=admin)
    assert r.status_code == 422


def test_upload_requires_admin(client, user):
    assert post_file(client, user, image_bytes(), "a.png").status_code == 403


def test_pdf_is_private_but_admin_can_view(client, admin, user, make_pattern):
    pdf = upload(client, admin, b"%PDF-1.4 maxfiy", "a.pdf")
    assert pdf["url"].startswith("private/") and pdf["thumb_url"] is None
    assert client.get(f"/media/{pdf['url'].split('/')[-1]}").status_code == 404

    p = make_pattern()
    f = client.post(f"/admin/patterns/{p['id']}/files",
                    {"url": pdf["url"], "kind": "download", "file_type": "pdf"}, headers=admin).json()
    url = f"/admin/patterns/{p['id']}/files/{f['id']}/content"
    r = client.get(url, headers=admin)
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert r.headers["cache-control"] == "no-store"
    assert b"".join(r.streaming_content) == b"%PDF-1.4 maxfiy"
    assert client.get(url, headers=user).status_code == 403


def test_file_url_must_come_from_uploads(client, admin, make_clothes, make_pattern):
    c = make_clothes()
    for bad in ("https://evil.example/x.png", "private/abc.pdf", "/media/../../.env"):
        r = client.post(f"/admin/clothes/{c['id']}/images", {"url": bad}, headers=admin)
        assert r.status_code == 422, bad

    p = make_pattern()
    img = upload(client, admin, image_bytes())
    # rasmni "download" sifatida yoki PDF'ni "preview" sifatida berib bo'lmaydi
    r = client.post(f"/admin/patterns/{p['id']}/files",
                    {"url": img["url"], "kind": "download", "file_type": "image"}, headers=admin)
    assert r.status_code == 422
    assert "PDF" in r.json()["detail"][0]["msg"]


def test_pattern_delete_hides_files(client, admin, make_pattern):
    p = make_pattern()
    assert client.delete(f"/admin/patterns/{p['id']}", headers=admin).status_code == 204
    assert client.get(f"/admin/patterns/{p['id']}", headers=admin).status_code == 404
    assert client.get("/admin/patterns", headers=admin).json()["total"] == 0
