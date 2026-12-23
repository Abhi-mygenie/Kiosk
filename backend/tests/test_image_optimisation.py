# Image optimisation feature: /api/img, /api/img/status, menu items image links, login regression
import io
import os
import time
from urllib.parse import quote, urlparse

import pytest
import requests
from PIL import Image

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
EMAIL = "manager@hyattcandolim.com"
PASSWORD = "Qplazm@10"

PROD_IMAGES = [
    "https://manage.mygenie.online/storage/restaurant_panel/aggregater_img/2026-05-30-6a1b10cc060f3.png",
    "https://manage.mygenie.online/storage/restaurant_panel/aggregater_img/2026-05-30-6a1a7f8ae859e.png",
]


def img(u, **kw):
    return requests.get(f"{BASE_URL}/api/img", params={"u": u}, timeout=90, **kw)


@pytest.fixture(scope="module")
def token():
    t0 = time.time()
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": EMAIL, "password": PASSWORD}, timeout=30)
    elapsed = time.time() - t0
    if r.status_code != 200:
        r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": EMAIL, "password": PASSWORD}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code} {r.text[:200]}")
    data = r.json()
    tok = data.get("token") or data.get("access_token")
    assert tok
    pytest.login_elapsed = elapsed
    return tok


# --- /api/img with production images ---
@pytest.mark.parametrize("url", PROD_IMAGES)
def test_img_resize_and_cache(url):
    t0 = time.time()
    r1 = img(url)
    t1 = time.time() - t0
    assert r1.status_code == 200, r1.text[:200]
    assert r1.headers["content-type"].startswith("image/webp")
    assert len(r1.content) < 300 * 1024, len(r1.content)
    im = Image.open(io.BytesIO(r1.content))
    im.load()
    assert im.format == "WEBP"
    assert im.width <= 800
    t0 = time.time()
    r2 = img(url)
    t2 = time.time() - t0
    assert r2.status_code == 200 and r2.content == r1.content
    print(f"{url[-20:]} first={t1:.2f}s second={t2:.2f}s size={len(r1.content)} dims={im.size}")
    assert t2 < 3


# --- /api/img security ---
@pytest.mark.parametrize("u", [
    "https://evil.com/a.png",
    "http://manage.mygenie.online/a.png",
    "https://manage.mygenie.online@evil.com/a.png",
    "https://manage.mygenie.online:8443/a.png",
    "",
    "garbage",
    "javascript:alert(1)",
    "https://user:pw@manage.mygenie.online/a.png",
    "https://[::1/a.png",
])
def test_img_rejects_bad_urls(u):
    r = img(u, allow_redirects=False)
    assert r.status_code == 400, (u, r.status_code)


def test_img_missing_param():
    r = requests.get(f"{BASE_URL}/api/img", timeout=30)
    assert r.status_code in (400, 422)


def test_img_missing_file_redirects():
    u = "https://manage.mygenie.online/storage/nope.png"
    r = img(u, allow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"] == u


# --- login + warm-up status ---
def test_login_fast_and_warmup(token):
    assert pytest.login_elapsed < 5, pytest.login_elapsed
    st = None
    for _ in range(30):
        st = requests.get(f"{BASE_URL}/api/img/status", timeout=15).json()
        if st["total"] >= 1 and not st["running"] and st["done"] == st["total"]:
            break
        time.sleep(2)
    print("warm status", st)
    assert st["total"] >= 1
    assert st["done"] == st["total"] and st["running"] is False


# --- menu items image links ---
def test_menu_items_image_links(token):
    r = requests.get(f"{BASE_URL}/api/menu/items", headers={"Authorization": f"Bearer {token}"}, timeout=30)
    assert r.status_code == 200
    items = r.json()
    print("items", len(items))
    assert len(items) == 53
    host = urlparse(BASE_URL).netloc
    opt = [i for i in items if "/api/img?u=" in (i.get("image") or "")]
    default = [i for i in items if "food-default-image" in (i.get("image") or "")]
    print("optimised", len(opt), "default", len(default))
    assert len(opt) >= 1
    for i in opt:
        assert i["image"].startswith(f"https://{host}/api/img?u="), i["image"]
        rr = requests.get(i["image"], timeout=60)
        assert rr.status_code == 200 and rr.headers["content-type"].startswith("image/webp")
    for i in default:
        assert "/api/img" not in i["image"]
    other = [i for i in items if i not in opt and i not in default]
    print("other image links", [i.get("image") for i in other][:5])


def test_menu_items_unauth():
    r = requests.get(f"{BASE_URL}/api/menu/items", timeout=30)
    assert r.status_code == 401


# --- regression of other GET endpoints ---
@pytest.mark.parametrize("path", ["/api/menu/categories", "/api/tables", "/api/config/branding", "/api/"])
def test_other_endpoints(token, path):
    r = requests.get(f"{BASE_URL}{path}", headers={"Authorization": f"Bearer {token}"}, timeout=30)
    print(path, r.status_code, r.text[:150])
    assert r.status_code == 200
