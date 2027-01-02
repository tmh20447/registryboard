import importlib, io, json
import pytest
from app import themes


def lum(c):
    v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def ratio(a, b):
    a, b = sorted((lum(a), lum(b)), reverse=True)
    return (a + .05) / (b + .05)


@pytest.mark.parametrize("name", themes.THEMES)
def test_theme_contrast(name):
    t = themes.THEMES[name]
    for fg, bg in (("ink", "bg"), ("ink", "surface"), ("muted", "bg"), ("muted", "surface"), ("accent_ink", "accent")):
        assert ratio(t[fg], t[bg]) >= 4.5, (name, fg, bg, round(ratio(t[fg], t[bg]), 2))


@pytest.fixture()
def m(tmp_path, monkeypatch):
    from app import config, main
    monkeypatch.setattr(config, "DATA", str(tmp_path))
    monkeypatch.setattr(config, "UPLOADS", str(tmp_path / "uploads"))
    main.app.secret_key = "t"
    main.fails.clear()
    return main


def signup(m, **kw):
    c = m.app.test_client()
    r = c.post("/setup", data={"password": "password1", "password2": "password1", "occasion": "baby", "title": "Test & Co", "theme": "coast", **kw})
    assert r.status_code == 302
    with c.session_transaction() as s:
        c.csrf = {"X-CSRF": s["csrf"]}
    return c


def cache(m, src_id, url, items):
    m.config.write("cache.json", {"sources": {src_id: {"url": url, "items": items, "ok": 1}}, "updated": 1})


def test_setup_only_once_and_auth(m):
    anon = m.app.test_client()
    assert anon.get("/").headers["Location"] == "/setup"
    c = signup(m, urls="https://www.amazon.com/baby-reg/x\nhttps://pinterest.com/a/b junk file:///etc/passwd")
    cfg = m.config.load()
    assert [s["kind"] for s in cfg["sources"]] == ["registry", "ideas"]
    assert anon.post("/setup", data={"password": "hijacked1", "password2": "hijacked1"}).headers["Location"] == "/admin"
    assert m.config.load()["admin"] == cfg["admin"]
    assert anon.get("/admin").headers["Location"] == "/login"
    assert anon.get("/api/state").status_code == 401 and anon.post("/api/save", json={}).status_code == 401
    assert c.post("/api/save", json={"title": "x"}).status_code == 403  # no CSRF header
    assert c.get("/admin").status_code == 200
    assert b"scrypt" not in c.get("/admin").data and "admin" not in c.get("/api/state").json["cfg"]
    # a session from before a password change stops working
    assert c.post("/api/password", json={"current": "password1", "password": "password2"}, headers=c.csrf).status_code == 200
    anon.post("/login", data={"password": "password1"})
    assert anon.get("/api/state").status_code == 401


def test_login_throttle(m):
    signup(m)
    c = m.app.test_client()
    for _ in range(10):
        c.post("/login", data={"password": "nope"})
    assert b"Too many" in c.post("/login", data={"password": "password1"}).data


def test_guest_password(m):
    c = signup(m)
    c.post("/api/password", json={"kind": "guest", "password": "party"}, headers=c.csrf)
    g = m.app.test_client()
    assert g.get("/").status_code == 401 and g.get("/custom.css").status_code == 401 and g.get("/share.png").status_code == 401
    assert g.post("/enter", data={"password": "party"}).status_code == 302
    assert g.get("/").status_code == 200


def test_public_page_escapes_and_drops_bought(m):
    c = signup(m, urls="https://shop.example.com/r")
    s = m.config.load()["sources"][0]
    mk = m.scrape.make
    cache(m, s["id"], s["url"], [
        mk("x", "x:1", "<script>alert(1)</script> bottle", want=3, got=1, price="$5.00", buy=s["url"]),
        mk("x", "x:2", "Bought crib", got=1, buy=s["url"]), mk("x", "x:3", "Hidden thing", buy=s["url"])])
    c.post("/api/save", json={"overrides": {"x:3": {"hidden": True}, "x:1": {"must": True}}}, headers=c.csrf)
    h = m.app.test_client().get("/").text
    assert "<script>alert" not in h and "&lt;script&gt;" in h
    assert "2 of 3 still needed" in h and "Most wanted" in h
    assert "Bought crib" not in h and "Hidden thing" not in h
    c.post("/api/save", json={"options": {"show_purchased": True}}, headers=c.csrf)
    assert "Bought crib" in m.app.test_client().get("/").text


def test_bad_settings_are_ignored(m):
    c = signup(m)
    c.post("/api/save", json={"admin": "x", "look": {"theme": "nope", "layout": "gallery", "photo": "../../etc/passwd", "colors": {"bg": "red;}", "ink": "#123456"}},
                              "brand": {"logo_size": 9999}, "options": {"refresh_minutes": 1}, "manual": [{"title": "A", "url": "javascript:alert(1)", "requested": "x"}]}, headers=c.csrf)
    g = m.config.load()
    assert g["admin"] != "x" and g["look"]["theme"] == "coast" and g["look"]["layout"] == "gallery" and g["look"]["photo"] == ""
    assert g["look"]["colors"] == {"ink": "#123456"} and g["brand"]["logo_size"] == 320 and g["options"]["refresh_minutes"] == 15
    assert g["manual"][0]["url"] == "" and g["manual"][0]["requested"] == 1


def test_custom_css_and_preview(m):
    c = signup(m)
    css = ".buy{color:red}</style><script>x</script>"
    c.post("/api/preview", json={"look": {"css": css}}, headers=c.csrf)
    p = c.get("/admin/preview").text
    assert ".buy{color:red}" in p and "</style><script>x" not in p
    assert "custom.css" not in c.get("/").text  # preview is not saved
    c.post("/api/save", json={"look": {"css": css}}, headers=c.csrf)
    assert "/custom.css?v=" in c.get("/").text
    r = c.get("/custom.css")
    assert r.mimetype == "text/css" and r.text == css


def test_upload(m):
    from PIL import Image
    c = signup(m)
    b = io.BytesIO(); Image.new("RGB", (3000, 1500), "red").save(b, "JPEG")
    up = lambda data, n: c.post("/api/upload", data={"file": (io.BytesIO(data), n)}, headers=c.csrf)
    d = up(b.getvalue(), "a.jpg").json
    assert Image.open(io.BytesIO(c.get(d["url"]).data)).size == (2000, 1000)
    assert up(b"<html>hi</html>", "a.png").status_code == 400
    r = c.get(up(b"<svg xmlns='http://www.w3.org/2000/svg'><script>1</script></svg>", "a.svg").json["url"])
    assert "sandbox" in r.headers["Content-Security-Policy"]
    assert c.get("/uploads/..%2fconfig.json").status_code == 404


def test_every_look_renders_and_icons(m):
    c = signup(m)
    for k, n in (("theme", themes.THEMES), ("layout", themes.LAYOUTS), ("header", themes.HEADERS)):
        for v in n:
            c.post("/api/save", json={"look": {k: v}}, headers=c.csrf)
            assert c.get("/").status_code == 200
    for v in themes.MARKS:
        c.post("/api/save", json={"brand": {"mark": v}}, headers=c.csrf)
        assert "<svg" in c.get("/").text
    for mode in ("auto", "monogram", "emoji", "upload"):
        c.post("/api/save", json={"favicon": {"mode": mode}}, headers=c.csrf)
        assert c.get("/favicon.svg").data.startswith(b"<svg")
    assert c.get("/icon.png").data[:4] == b"\x89PNG" and c.get("/share.png").data[:4] == b"\x89PNG"


def test_failed_refresh_keeps_last_list(m, monkeypatch):
    signup(m, urls="https://shop.example.com/r")
    monkeypatch.setattr(m.brand, "png_icon", lambda c: 0); monkeypatch.setattr(m.brand, "share_image", lambda c: 0)
    monkeypatch.setattr(m.scrape, "read", lambda s: {"items": [m.scrape.make("x", "x:1", "Soft bib", buy=s["url"])], "meta": {}, "method": "t", "qty_known": True})
    m.refresh()

    def boom(s): raise m.scrape.ReadError("blocked")
    monkeypatch.setattr(m.scrape, "read", boom)
    m.refresh()
    row = next(iter(m.config.read("cache.json", {})["sources"].values()))
    assert row["error"] == "blocked" and len(row["items"]) == 1
    assert "Soft bib" in m.app.test_client().get("/").text


def test_proxy_sign_in(m, monkeypatch):
    signup(m)
    c = m.app.test_client()
    h = {"X-RegistryBoard-Proxy": "s3", "X-authentik-username": "me"}
    assert c.get("/admin", headers=h).status_code == 302
    monkeypatch.setattr(m, "PROXY_SECRET", "s3")
    assert c.get("/admin", headers=h).status_code == 200
    assert c.get("/admin", headers={**h, "X-RegistryBoard-Proxy": "no"}).status_code == 302


@pytest.mark.parametrize("g", themes.GRADIENTS)
@pytest.mark.parametrize("t", themes.THEMES)
def test_text_reads_on_every_gradient(g, t):
    stops, p = themes.GRADIENTS[g][1:4], themes.THEMES[t]
    for c in (themes.readable(stops, p["ink"]), themes.readable(stops, p["muted"])):
        assert min(ratio(c, s) for s in stops) >= 4.5


def test_party_text_contrast():
    for k, (_, pair) in themes.PARTY_COLORS.items():
        if pair:
            assert ratio(themes.readable((pair[0],), "#ffffff"), pair[0]) >= 4.5, k


def test_party_presets_and_page(m):
    c = signup(m)
    for k, (_, x) in themes.PARTIES.items():
        g = x["gradient"]
        look = {"gradient": dict(zip(("from", "via", "to", "angle"), themes.GRADIENTS[g][1:]), on=True)} if g else {}
        r = c.post("/api/save", json={"celebrate": x["celebrate"], "look": look}, headers=c.csrf).json["cfg"]
        assert r["celebrate"]["effect"] == x["celebrate"]["effect"] and r["celebrate"]["ribbon"]["style"] == x["celebrate"]["ribbon"]["style"], k
        h = m.app.test_client().get("/").text
        assert ("<dialog" in h) == (x["celebrate"]["popup"]["kind"] != "none") and 'data-play="auto"' in h
        assert ('class="unrevealed"' in h) == (x["celebrate"]["popup"]["kind"] in ("reveal", "guess"))


def test_bad_party_values(m):
    c = signup(m)
    r = c.post("/api/save", json={"celebrate": {"effect": "x", "color1": "red;}", "popup": {"kind": "message", "heading": "<b>hi</b>", "photo": "../x"}},
                                  "look": {"gradient": {"on": True, "from": "url(x)", "angle": 999}}}, headers=c.csrf).json["cfg"]
    assert r["celebrate"]["effect"] == "none" and r["celebrate"]["color1"] == "#c93a70" and r["celebrate"]["popup"]["photo"] == ""
    assert r["look"]["gradient"]["from"] == "#ffe3ec" and r["look"]["gradient"]["angle"] == 360
    assert "&lt;b&gt;hi" in c.get("/").text


def test_mystery_guest(m):
    from app.critters import CRITTERS
    import xml.dom.minidom
    c = signup(m)
    c.post("/api/save", json={"celebrate": {"popup": {"kind": "guess", "name": "Ada <3", "critter": "otter"}}}, headers=c.csrf)
    h = c.get("/").text
    assert "/critter/otter.svg" in h and 'aria-label="Ada &lt;3"' in h and h.count('style="--n:') == 5
    for k in CRITTERS:
        xml.dom.minidom.parseString(c.get(f"/critter/{k}.svg").data)
    assert c.get("/critter/nope.svg").status_code == 404


def test_password_reset_keeps_everything(m):
    signup(m, urls="https://shop.example.com/r")
    cfg = m.config.load(); cfg["admin"] = ""; m.config.save(cfg)
    c = m.app.test_client()
    page = c.get("/setup").text
    assert "Choose a new password" in page and 'name="urls"' not in page
    assert c.post("/setup", data={"password": "password9", "password2": "password9"}).status_code == 302
    new = m.config.load()
    assert len(new["sources"]) == 1 and new["look"]["theme"] == "coast" and new["title"] == "Test & Co"
    assert c.get("/admin").status_code == 200


def test_guest_and_admin_limits_are_separate(m):
    c = signup(m)
    c.post("/api/password", json={"kind": "guest", "password": "party"}, headers=c.csrf)
    g = m.app.test_client()
    for _ in range(10):
        g.post("/enter", data={"password": "nope"})
    assert b"Too many" in g.post("/enter", data={"password": "party"}).data
    assert g.post("/login", data={"password": "password1"}).status_code == 302


def test_limits_per_visitor_behind_proxies(m, monkeypatch):
    signup(m)
    c = m.app.test_client()
    via = lambda ip, pw: c.post("/login", data={"password": pw}, headers={"X-Forwarded-For": f"6.6.6.6, {ip}, 172.18.0.5"})
    monkeypatch.setattr(m.app.wsgi_app, "x_for", 2)
    for _ in range(10):
        via("203.0.113.1", "nope")
    assert b"Too many" in via("203.0.113.1", "password1").data
    assert via("203.0.113.2", "password1").status_code == 302


def test_forwarded_address_is_ignored_by_default(m):
    signup(m)
    c = m.app.test_client()
    for n in range(10):
        c.post("/login", data={"password": "nope"}, headers={"X-Forwarded-For": f"203.0.113.{n}"})
    assert b"Too many" in c.post("/login", data={"password": "password1"}, headers={"X-Forwarded-For": "203.0.113.99"}).data


def test_cookie_secure_only_on_https(m):
    signup(m)
    for proto in ("http", "https"):
        r = m.app.test_client().post("/login", data={"password": "password1"}, headers={"X-Forwarded-Proto": proto})
        assert ("Secure" in r.headers["Set-Cookie"]) == (proto == "https")


def test_robots_and_previews(m):
    c = signup(m)
    assert c.get("/robots.txt").text == "User-agent: *\nDisallow: /admin\nDisallow: /api/\n"
    r = c.get("/")
    assert r.headers["X-Robots-Tag"] == "noindex, nofollow"
    assert 'property="og:type" content="website"' in r.text and 'property="og:url" content="http://localhost/"' in r.text and "summary_large_image" in r.text
    assert f'name="theme-color" content="{themes.THEMES["coast"]["bg"]}"' in r.text


@pytest.mark.parametrize("path,body", [("save", "{"), ("save", "[]"), ("save", '{"sources": [1]}'), ("save", '{"manual": ["x"]}'), ("save", '{"sources": [{"url": "https://a.example/", "id": [1]}]}'),
                                       ("preview", "nope"), ("test", "null"), ("test", '{"url": "https://a.example/", "selectors": "x"}'), ("password", "[]"), ("password", '{"kind": "guest", "password": 5}')])
def test_malformed_json(m, path, body):
    c = signup(m)
    before = m.config.load()
    r = c.post(f"/api/{path}", data=body, content_type="application/json", headers=c.csrf)
    assert r.status_code == 400 and r.json["error"] and m.config.load() == before


def test_setup_token(m, monkeypatch):
    monkeypatch.setattr(m, "SETUP_TOKEN", "s3cret")
    c, form = m.app.test_client(), {"password": "password1", "password2": "password1"}
    assert c.get("/setup").status_code == 403 and c.post("/setup?token=no", data=form).status_code == 403
    assert not m.config.load()["admin"]
    assert c.get("/setup?token=s3cret").status_code == 200
    assert c.post("/setup?token=s3cret", data=form).headers["Location"] == "/admin"


@pytest.mark.parametrize("size", [(900, 300), (300, 900), (60, 40), (400, 400)])
def test_logo_holds_its_place(m, size):
    """The space kept before the logo loads is the size it always had."""
    from PIL import Image
    c = signup(m)
    b = io.BytesIO(); Image.new("RGB", size, "red").save(b, "PNG")
    name = c.post("/api/upload", data={"file": (io.BytesIO(b.getvalue()), "a.png")}, headers=c.csrf).json["name"]
    c.post("/api/save", json={"brand": {"mode": "logo", "logo": name}}, headers=c.csrf)
    h, css = c.get("/").text, open("app/static/public.css").read()
    assert f"--w:{size[0]};--h:{size[1]}" in h

    def box(pg, html, load):
        pg.route("**/*", lambda r: r.fulfill(body=b.getvalue(), content_type="image/png") if load and "/uploads/" in r.request.url else
                 r.fulfill(body=html, content_type="text/html") if r.request.url == "http://rb.test/" else r.abort())
        pg.goto("http://rb.test/")
        pg.add_style_tag(content=css)
        out = pg.evaluate("(({width:w,height:h})=>[w,h])(document.querySelector('.mark').getBoundingClientRect())")
        pg.unroute("**/*")
        return out
    for w in (390, 1200):
        with m.scrape.Browser(viewport={"width": w, "height": 900}) as pg:
            before = box(pg, h.replace("mark logo sized", "mark logo"), True)
            assert box(pg, h, True) == pytest.approx(before, abs=1)
            # an undecided picture, not a broken one
            assert box(pg, h.replace("<img class", "<canvas class", 1), False)[0] == pytest.approx(before[0], abs=1)
