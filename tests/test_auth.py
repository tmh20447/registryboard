import base64, hashlib, http.server, json, threading, urllib.parse
import pytest
from app import auth, themes
from tests.test_app import m, signup, ratio  # noqa: F401


class IdP(http.server.BaseHTTPRequestHandler):
    who, codes, issuer = {}, {}, ""

    def log_message(self, *a): pass

    def out(self, code, obj):
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(json.dumps(obj).encode())

    def do_GET(self):
        if self.headers["User-Agent"].startswith("Python"):
            return self.out(403, {})
        if self.path.endswith("openid-configuration"):
            b = IdP.issuer
            return self.out(200, {"issuer": b + "/", "authorization_endpoint": b + "/authorize", "token_endpoint": b + "/token", "userinfo_endpoint": b + "/me"})
        self.out(200, IdP.who) if self.headers.get("Authorization") == "Bearer good" else self.out(401, {})

    def do_POST(self):
        f = dict(urllib.parse.parse_qsl(self.rfile.read(int(self.headers["Content-Length"])).decode()))
        want = IdP.codes.pop(f["code"], None)
        got = base64.urlsafe_b64encode(hashlib.sha256(f["code_verifier"].encode()).digest()).rstrip(b"=").decode()
        self.out(200, {"access_token": "good"}) if want == (got, f["redirect_uri"]) else self.out(400, {"error_description": "bad code"})


@pytest.fixture()
def idp(monkeypatch):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), IdP)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    IdP.issuer = f"http://127.0.0.1:{srv.server_port}/app"
    IdP.who = {"sub": "1", "preferred_username": "Boss", "email": "boss@example.com", "email_verified": False, "groups": ["Family"]}
    monkeypatch.setattr(auth, "ISSUER", IdP.issuer + "/"); monkeypatch.setattr(auth, "CLIENT_ID", "rb"); monkeypatch.setattr(auth, "ADMINS", ["boss"])
    auth._doc.clear()
    yield IdP
    srv.shutdown(); auth._doc.clear()


def go(c, tamper=None, **kw):
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(c.get("/auth/login", **kw).headers["Location"]).query))
    assert q["code_challenge_method"] == "S256" and q["redirect_uri"].endswith("/auth/callback")
    IdP.codes["abc"] = (q["code_challenge"], q["redirect_uri"])
    return c.get("/auth/callback", query_string={"code": "abc", "state": tamper or q["state"]}, **kw), q


def test_sign_in(m, idp):
    signup(m); c = m.app.test_client()
    assert "Sign in with Authentik" in c.get("/login").text
    r, q = go(c)
    assert r.headers["Location"] == "/admin" and c.get("/admin").status_code == 200
    assert c.post("/api/save", json={}).status_code == 403  # CSRF still applies


def test_https_behind_proxy(m, idp):
    signup(m)
    _, q = go(m.app.test_client(), headers={"X-Forwarded-Proto": "https", "Host": "gifts.example.com"})
    assert q["redirect_uri"] == "https://gifts.example.com/auth/callback"


@pytest.mark.parametrize("admins,ok", [(["someone"], False), ([], False), (["boss@example.com"], False), (["group:family"], True), (["family"], False)])
def test_only_listed_people(m, idp, monkeypatch, admins, ok):
    monkeypatch.setattr(auth, "ADMINS", admins); signup(m); c = m.app.test_client()
    r, _ = go(c)
    assert (r.status_code == 302) is ok and (c.get("/admin").status_code == 200) is ok
    if not ok:
        assert "signed in as Boss" in r.text


def test_verified_email_and_removal(m, idp, monkeypatch):
    idp.who["email_verified"] = True; monkeypatch.setattr(auth, "ADMINS", ["boss@example.com"]); signup(m); c = m.app.test_client(); go(c)
    assert c.get("/admin").status_code == 200
    monkeypatch.setattr(auth, "ADMINS", ["other"])  # taken off the list: existing session stops working
    assert c.get("/admin").status_code == 302


def test_forged_or_replayed_callback(m, idp):
    signup(m); c = m.app.test_client()
    r, q = go(c, tamper="wrong")
    assert r.status_code == 403 and c.get("/admin").status_code == 302
    r, q = go(c); c.post("/logout")
    assert c.get("/auth/callback", query_string={"code": "abc", "state": q["state"]}).status_code == 403


def test_sso_only(m, idp, monkeypatch):
    signup(m); monkeypatch.setattr(auth, "ONLY", True); c = m.app.test_client()
    c.post("/login", data={"password": "password1"})
    assert c.get("/admin").status_code == 302 and c.get("/login").headers["Location"] == "/auth/login"
    go(c); assert c.get("/admin").status_code == 200
    assert m.app.test_client().get("/").status_code == 200  # guests are unaffected


def test_first_run_with_sso_only(m, idp, monkeypatch):
    monkeypatch.setattr(auth, "ONLY", True); c = m.app.test_client()
    assert c.get("/setup").headers["Location"] == "/auth/login"
    assert c.post("/setup", data={"password": "hijacked1", "password2": "hijacked1"}).headers["Location"] == "/auth/login"
    go(c); assert c.post("/setup", data={"occasion": "pet"}).headers["Location"] == "/admin"
    assert m.config.load()["title"] == "New Pet Registry"


def test_off_by_default(m):
    signup(m); c = m.app.test_client()
    assert c.get("/auth/login").status_code == 404 and c.get("/auth/callback").status_code == 404 and "Authentik" not in c.get("/login").text


def test_provider_down(m, idp, monkeypatch):
    signup(m); monkeypatch.setattr(auth, "ISSUER", "http://127.0.0.1:1"); auth._doc.clear()
    r = m.app.test_client().get("/auth/login")
    assert r.status_code == 403 and "Couldn't reach" in r.text.replace("&#39;", "'")


@pytest.mark.parametrize("k", themes.OCCASIONS)
def test_occasions(m, k):
    o = themes.OCCASIONS[k]
    assert o["theme"] in themes.THEMES and o["layout"] in themes.LAYOUTS and (not o["party"] or o["party"] in themes.PARTIES)
    if o["groups"]:
        assert o["groups"] in themes.GROUPS
    m.signup = None
    c = m.app.test_client()
    c.post("/setup", data={"password": "password1", "password2": "password1", "occasion": k, "event_date": "2099-01-02"})
    cfg = m.config.load()
    assert cfg["title"] == o["title"] and cfg["look"]["theme"] == o["theme"] and cfg["message"] == o["message"]
    with c.session_transaction() as s:
        h = {"X-CSRF": s["csrf"]}
    key, label, _ = o["fields"][0]
    c.post("/api/save", json={"details": {key: "<b>Zed</b>", "bogus": "x"}}, headers=h)
    page = c.get("/").text
    assert "&lt;b&gt;Zed" in page and "bogus" not in m.config.load()["details"] and (not o["when"] or o["when"] in page)
    assert c.get("/admin").status_code == 200


@pytest.mark.parametrize("kind,title,group", [("pet", "Nylon dog leash", "Walks & collars"), ("classroom", "Crayola crayons 24 pack", "Arts & crafts"), ("drive", "Canned chicken soup", "Food & pantry"),
                                              ("kids", "Magnetic building blocks play set", "Toys & games"), ("graduation", "Twin XL sheet set", "Dorm & apartment"), ("birthday", "Wireless headphones", "Tech & gaming"), ("housewarming", "Cordless drill", "Tools & hardware")])
def test_sorting(m, kind, title, group):
    cfg = m.config.merge(m.config.DEFAULT, {"occasion": kind})
    assert m.group_of({"title": title}, cfg) == group


def test_admin_colors_readable():
    import re
    css = open("app/static/admin.css").read()
    for block in (re.search(r":root\{(.*?)\}", css)[1], re.search(r"data-mode=dark\]\{(.*?)\}", css)[1]):
        v = {k: ("#" + "".join(c * 2 for c in x[1:]) if len(x) == 4 else x) for k, x in re.findall(r"--(\w+):(#\w+)", block)}
        for fg, bg in (("ink", "bg"), ("ink", "card"), ("ink", "field"), ("ink", "pick"), ("ink", "note"), ("muted", "bg"), ("muted", "card"), ("muted", "pick"), ("go", "card"), ("gotext", "go"), ("warn", "warnbg"), ("barink", "bar")):
            assert ratio(v[fg], v[bg]) >= 4.5, (fg, bg, ratio(v[fg], v[bg]))


def test_https_through_the_real_server(m, idp):
    import urllib.error, urllib.request
    from waitress.server import create_server
    signup(m)
    srv = create_server(m.app, **{**m.SERVER, "host": "127.0.0.1", "port": 0})
    threading.Thread(target=srv.run, daemon=True).start()

    class Stay(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a): return None
    req = urllib.request.Request(f"http://127.0.0.1:{srv.effective_port}/auth/login", headers={"X-Forwarded-Proto": "https", "Host": "gifts.example.com"})
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.build_opener(Stay).open(req)
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(e.value.headers["Location"]).query))
    srv.close()
    assert q["redirect_uri"] == "https://gifts.example.com/auth/callback"
