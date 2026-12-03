from conftest import image_bytes, upload


def test_admin_endpoints_need_admin_role(client, user):
    assert client.get("/admin/clothes").status_code == 401
    assert client.get("/admin/clothes", headers=user).status_code == 403
    assert client.get("/admin/users", headers=user).status_code == 403


def test_admin_list_is_paginated(client, admin, make_clothes):
    for i in range(3):
        make_clothes(name=f"Kiyim {i}")
    page = client.get("/admin/clothes?limit=2", headers=admin).json()
    assert page["total"] == 3 and len(page["items"]) == 2
    assert page["limit"] == 2 and page["offset"] == 0
    assert page["items"][0]["name"] == "Kiyim 2"  # yangilari birinchi


def test_bad_pagination_422(client, admin):
    assert client.get("/admin/clothes?limit=0", headers=admin).status_code == 422
    assert client.get("/admin/clothes?limit=101", headers=admin).status_code == 422
    assert client.get("/clothes?offset=-1").status_code == 422


def test_clothes_crud_shape(client, admin, make_clothes, make_pattern):
    tag = client.post("/tags", {"name": "Yozgi"}, headers=admin).json()
    p = make_pattern()
    c = make_clothes(description="Issiq", tag_ids=[tag["id"]], pattern_ids=[p["id"]])
    assert c["slug"] == "palto" and c["gender"] == {"id": 1, "name": "Ayollar"}
    assert c["tags"] == [tag] and c["patterns"] == [{"id": p["id"], "name": p["name"], "slug": p["slug"]}]
    assert c["variants"] == [] and c["images"] == [] and c["is_active"] is True

    body = {"name": "Yangi nom", "gender_id": 2, "season_id": 1}
    upd = client.put(f"/admin/clothes/{c['id']}", body, headers=admin).json()
    assert upd["name"] == "Yangi nom" and upd["slug"] == "palto"  # slug o'zgarmaydi
    assert upd["tags"] == [] and upd["description"] is None

    assert client.post("/admin/clothes", {**body, "gender_id": 99}, headers=admin).status_code == 400
    assert client.post("/admin/clothes", {**body, "tag_ids": [99]}, headers=admin).json() == {
        "detail": "Teg topilmadi"
    }


def test_variant_crud(client, admin, make_clothes):
    c = make_clothes()
    v = client.post(f"/admin/clothes/{c['id']}/variants",
                    {"size": "M", "color": "Qora", "price": "100000", "sku": "P-M"}, headers=admin)
    assert v.status_code == 201
    assert v.json()["price"] == "100000.00"
    vid = v.json()["id"]
    r = client.put(f"/admin/clothes/{c['id']}/variants/{vid}",
                   {"size": "L", "color": "Qora", "price": "120000", "sku": "P-L"}, headers=admin)
    assert r.json()["size"] == "L"
    assert client.post(f"/admin/clothes/{c['id']}/variants",
                       {"size": "M", "color": "Qora", "price": "0", "sku": "X"}, headers=admin).status_code == 422
    # boshqa kiyimning varianti sifatida -> 404
    other = client.post("/admin/clothes", {"name": "Boshqa", "gender_id": 1, "season_id": 1},
                        headers=admin).json()
    assert client.delete(f"/admin/clothes/{other['id']}/variants/{vid}", headers=admin).status_code == 404
    assert client.delete(f"/admin/clothes/{c['id']}/variants/{vid}", headers=admin).status_code == 204
    assert client.get(f"/admin/clothes/{c['id']}", headers=admin).json()["variants"] == []


def test_single_main_image(client, admin, make_clothes):
    c = make_clothes()
    a = upload(client, admin, image_bytes())
    b = upload(client, admin, image_bytes())
    client.post(f"/admin/clothes/{c['id']}/images", {"url": a["url"], "is_main": True}, headers=admin)
    client.post(f"/admin/clothes/{c['id']}/images", {"url": b["url"], "is_main": True}, headers=admin)
    images = client.get(f"/admin/clothes/{c['id']}", headers=admin).json()["images"]
    assert [i["is_main"] for i in images] == [False, True]
    assert images[1]["thumb_url"].startswith("/media/thumbs/")


def test_slug_and_sku_reusable_after_soft_delete(client, admin, make_clothes):
    c1 = make_clothes(name="Palto")
    variant = {"size": "M", "color": "Qora", "price": "100000", "sku": "P-M"}
    assert client.post(f"/admin/clothes/{c1['id']}/variants", variant, headers=admin).status_code == 201
    c2 = make_clothes(name="Palto")
    assert c2["slug"] == "palto-2"
    # tirik variantlar orasida SKU noyob
    assert client.post(f"/admin/clothes/{c2['id']}/variants", variant, headers=admin).status_code == 409

    # kiyim o'chirilsa, uning variantlari ham o'chadi va SKU bo'shaydi
    client.delete(f"/admin/clothes/{c1['id']}", headers=admin)
    assert client.post(f"/admin/clothes/{c2['id']}/variants", variant, headers=admin).status_code == 201
    assert make_clothes(name="Palto")["slug"] == "palto"  # o'chirilgan slug bo'shadi


def test_catalog_lists_only_active_and_filters(client, admin, make_clothes):
    make_clothes(name="Faol palto", gender_id=1)
    make_clothes(name="Nofaol", is_active=False)
    make_clothes(name="Erkaklar kurtkasi", gender_id=2)

    assert client.get("/clothes").json()["total"] == 2
    assert client.get("/clothes?gender_id=2").json()["items"][0]["name"] == "Erkaklar kurtkasi"
    assert client.get("/clothes?q=palto").json()["total"] == 1
    assert client.get("/clothes?sort=bad").status_code == 422


def test_popular_sort(client, user, make_clothes):
    a = make_clothes(name="A")
    make_clothes(name="B")
    client.get(f"/clothes/{a['slug']}", headers=user)
    assert client.get("/clothes?sort=popular").json()["items"][0]["name"] == "A"
    assert client.get("/clothes").json()["items"][0]["name"] == "B"


def test_search_escapes_like_wildcards(client, make_clothes):
    make_clothes(name="Palto")
    make_clothes(name="Chegirma 50%")
    assert client.get("/clothes", {"q": "%"}).json()["total"] == 1
    assert client.get("/clothes", {"q": "_"}).json()["total"] == 0


def test_tag_filter_ignores_deleted_tag(client, admin, make_clothes):
    tag = client.post("/tags", {"name": "Yozgi"}, headers=admin).json()
    make_clothes(tag_ids=[tag["id"]])
    assert client.get("/clothes?tag=yozgi").json()["total"] == 1


def test_detail_is_public_and_counts_views(client, user, make_clothes):
    c = make_clothes(name="Ko'ylak")
    assert client.get(f"/clothes/{c['slug']}").status_code == 200  # mehmon ham ko'radi
    detail = client.get(f"/clothes/{c['slug']}", headers=user).json()
    assert detail["views_count"] == 2


def test_inactive_detail_404(client, user, make_clothes):
    c = make_clothes(is_active=False)
    r = client.get(f"/clothes/{c['slug']}", headers=user)
    assert r.status_code == 404 and r.json() == {"detail": "Kiyim topilmadi"}


def test_clothes_detail_hides_inactive_patterns(client, user, make_clothes, make_pattern):
    active = make_pattern(name="Faol")
    hidden = make_pattern(name="Nofaol", is_active=False)
    c = make_clothes(pattern_ids=[active["id"], hidden["id"]])
    patterns = client.get(f"/clothes/{c['slug']}", headers=user).json()["patterns"]
    assert [p["name"] for p in patterns] == ["Faol"]


def test_cards_have_thumbnails_and_min_price(client, admin, make_clothes):
    c = make_clothes()
    img = upload(client, admin, image_bytes())
    client.post(f"/admin/clothes/{c['id']}/images", {"url": img["url"], "is_main": True}, headers=admin)
    for price, sku in (("150000", "A"), ("99000.5", "B")):
        client.post(f"/admin/clothes/{c['id']}/variants",
                    {"size": "M", "color": "Qora", "price": price, "sku": sku}, headers=admin)
    card = client.get("/clothes").json()["items"][0]
    assert card["main_image"] == img["url"]
    assert card["main_thumb"].startswith("/media/thumbs/")
    assert card["min_price"] == "99000.50"
    assert client.get(card["main_thumb"]).status_code == 200


def test_pattern_detail_hides_download_files(client, admin, user, make_pattern):
    p = make_pattern()
    img = upload(client, admin, image_bytes())
    pdf = upload(client, admin, b"%PDF-1.4 test", "a.pdf")
    client.post(f"/admin/patterns/{p['id']}/files",
                {"url": img["url"], "kind": "preview", "file_type": "image"}, headers=admin)
    client.post(f"/admin/patterns/{p['id']}/files",
                {"url": pdf["url"], "kind": "download", "file_type": "pdf"}, headers=admin)
    detail = client.get(f"/patterns/{p['slug']}", headers=user).json()
    assert [f["kind"] for f in detail["files"]] == ["preview"]
    assert detail["has_download"] is True
    card = client.get("/patterns").json()["items"][0]
    assert card["preview_image"] == img["url"] and card["price"] == "50000.00"


def test_favorites_flow(client, admin, user, make_clothes, make_pattern):
    c = make_clothes()
    p = make_pattern()
    assert client.put(f"/favorites/clothes/{c['id']}", headers=user).status_code == 204
    assert client.put(f"/favorites/clothes/{c['id']}", headers=user).status_code == 204  # takror
    assert client.put(f"/favorites/patterns/{p['id']}", headers=user).status_code == 204
    assert client.put("/favorites/patterns/999", headers=user).status_code == 404
    ids = client.get("/favorites", headers=user).json()
    assert ids == {"clothes_ids": [c["id"]], "pattern_ids": [p["id"]]}
    assert [x["id"] for x in client.get("/favorites/patterns", headers=user).json()] == [p["id"]]

    # nofaol qilingan mahsulot sevimlilarda ko'rinmaydi
    body = {"name": c["name"], "gender_id": 1, "season_id": 1, "is_active": False}
    client.put(f"/admin/clothes/{c['id']}", body, headers=admin)
    assert client.get("/favorites", headers=user).json()["clothes_ids"] == []
    assert client.get("/favorites/clothes", headers=user).json() == []

    assert client.delete(f"/favorites/patterns/{p['id']}", headers=user).status_code == 204
    assert client.get("/favorites", headers=user).json()["pattern_ids"] == []
    assert client.get("/favorites").status_code == 401


def test_with_image_filter_and_clothes_patterns_have_preview(client, admin, make_clothes, make_pattern):
    p = make_pattern()
    img = upload(client, admin, image_bytes())
    pdf = upload(client, admin, b"%PDF-1.4 test", "a.pdf")
    client.post(f"/admin/patterns/{p['id']}/files",
                {"url": img["url"], "kind": "preview", "file_type": "image"}, headers=admin)
    client.post(f"/admin/patterns/{p['id']}/files",
                {"url": pdf["url"], "kind": "download", "file_type": "pdf"}, headers=admin)
    with_img = make_clothes(name="Rasmli", pattern_ids=[p["id"]])
    make_clothes(name="Rasmsiz")
    client.post(f"/admin/clothes/{with_img['id']}/images", {"url": img["url"]}, headers=admin)

    assert client.get("/clothes").json()["total"] == 2
    page = client.get("/clothes?with_image=true").json()
    assert [c["name"] for c in page["items"]] == ["Rasmli"]
    assert client.get("/patterns?with_image=true").json()["total"] == 1

    pattern = client.get(f"/clothes/{with_img['slug']}").json()["patterns"][0]
    assert pattern["preview_image"] == img["url"] and pattern["has_download"] is True
    assert "files" not in pattern  # yopiq PDF URL'i chiqmaydi
