"""RegistryBoard: every gift registry on one page you host yourself."""
import copy, hashlib, hmac, io, logging, os, re, secrets, threading, time
from datetime import date, datetime
from flask import Flask, Response, abort, jsonify, make_response, redirect, render_template, request, send_file, send_from_directory, session, url_for
from flask.sessions import SecureCookieSessionInterface
from markupsafe import Markup
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash, generate_password_hash
from . import auth, brand, config, demo, scrape, themes
from .critters import CRITTERS

VERSION = os.environ.get("APP_VERSION", "dev")
SETUP_TOKEN = os.environ.get("SETUP_TOKEN", "").strip()
PROXY_SECRET = os.environ.get("PROXY_SECRET", "")
PROXY_USER_HEADER = os.environ.get("PROXY_USER_HEADER", "X-authentik-username")
DEMO = os.environ.get("DEMO", "") == "1"
_hops = os.environ.get("TRUSTED_PROXIES", "").strip()
TRUSTED_PROXIES = int(_hops) if re.fullmatch(r"[0-9]", _hops) else 0  # proxies in front that add to X-Forwarded-For
log = logging.getLogger("registryboard")
# waitress drops X-Forwarded-Proto unless told not to, and ProxyFix needs it to build https links.
SERVER = dict(host="0.0.0.0", port=8080, threads=8, ident=None, clear_untrusted_proxy_headers=False)

app = Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=12 * 1024 * 1024, SESSION_COOKIE_NAME="registryboard", SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_HTTPONLY=True, PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 30)
# x_proto makes links https behind a proxy. x_for stays off unless asked for, since anyone can send that header.
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=TRUSTED_PROXIES, x_proto=1, x_host=0)
app.json.sort_keys = False
app.jinja_env.policies["json.dumps_kwargs"] = {"sort_keys": False}
app.jinja_env.trim_blocks = app.jinja_env.lstrip_blocks = True


class Sessions(SecureCookieSessionInterface):
    """Mark the cookie Secure on https, and leave it usable on a plain http home network."""
    def get_cookie_secure(self, app):
        return request.is_secure


app.session_interface = Sessions()

wake, running = threading.Event(), threading.Event()
previews, fails = {}, {}


# ------------------------------------------------------------------ refreshing
def refresh():
    cfg, cache = config.load(), config.read("cache.json", {"sources": {}})
    running.set()
    try:
        for src in cfg["sources"]:
            row = cache["sources"].setdefault(src["id"], {"items": []})
            now = time.time()
            try:
                res = scrape.read(src)
                row.update(items=res["items"], meta=res["meta"], method=res["method"], qty_known=res["qty_known"], error="", ok=now, checked=now)
                log.info("%s: %d items (%s)", scrape.store_of(src["url"])[1], len(res["items"]), res["method"])
            except Exception as e:  # keep the last good list
                row.update(error=str(e)[:300] if isinstance(e, scrape.ReadError) else f"{type(e).__name__}: {str(e)[:200]}", checked=now)
                log.warning("%s: %s", scrape.store_of(src["url"])[1], row["error"])
            row["url"] = src["url"]
            keep = {s["id"] for s in config.load()["sources"]}
            cache["sources"] = {k: v for k, v in cache["sources"].items() if k in keep}
            cache["updated"] = time.time()
            config.write("cache.json", cache)
        try:
            brand.png_icon(cfg), brand.share_image(cfg)
        except Exception as e:
            log.warning("could not draw icons: %s", e)
    finally:
        running.clear()


def loop():
    while True:
        wake.clear()
        try:
            if config.load()["admin"]:
                refresh()
        except Exception:
            log.exception("refresh failed")
        wake.wait(config.load()["options"]["refresh_minutes"] * 60)


# ------------------------------------------------------------------ page data
def group_of(item, cfg):
    kind = themes.OCCASIONS[cfg["occasion"]]["groups"]
    if item.get("fund"):
        return "Funds & gift cards"
    for text in (item["title"], item.get("category") or ""):
        for name, rx in themes.GROUPS.get(kind, ()):
            if re.search(rx, text, re.I):
                return name
    return item.get("category") or "More gifts"


def money(s):
    m = re.search(r"\d[\d,]*(?:\.\d+)?", s or "")
    return float(m[0].replace(",", "")) if m else 0


def collect(cfg, everything=False):
    """All items after overrides: (gifts, ideas, stores)."""
    cache = config.read("cache.json", {"sources": {}})
    gifts, ideas, stores = [], [], {}
    for src in cfg["sources"]:
        key, name, color = scrape.store_of(src["url"])
        name = src["name"] or name
        row = cache["sources"].get(src["id"], {})
        fresh = row.get("url") == src["url"]
        if src["kind"] == "registry":
            stores[src["id"]] = {"key": src["id"], "name": name, "color": color, "url": src["url"], "count": 0}
        for i in row.get("items", []) if fresh else []:
            i = dict(i, source=src["id"], store_name=name, color=color)
            (gifts if src["kind"] == "registry" else ideas).append(i)
    for m in cfg["manual"]:
        k, name, color = scrape.store_of(m["url"]) if m["url"] else ("", "", "")
        gifts.append(dict(m, needed=max(m["requested"] - m["purchased"], 0), buy_url=m["url"], source="manual", store_name=name, color=color, qty_known=True, manual=True))
    out, seen = [], set()
    for i in gifts + ideas:
        o = cfg["overrides"].get(i["id"], {})
        i.update(hidden=bool(o.get("hidden")), must_have=bool(o.get("must") or i.get("must_have")),
                 title=o.get("title") or i["title"], value=money(i.get("price")))
        i["group"] = o.get("category") or (i["category"] if i.get("manual") and i.get("category") else group_of(i, cfg))
        if re.match(config.UPLOAD_RE, i.get("image") or ""):
            i["image"] = url_for("upload", name=i["image"])
        if (i["source"], i["id"]) in seen:
            continue
        seen.add((i["source"], i["id"]))
        out.append(i)
    gift_n = {s["id"] for s in cfg["sources"] if s["kind"] == "registry"} | {"manual"}
    gifts = [i for i in out if i["source"] in gift_n]
    ideas = [i for i in out if i["source"] not in gift_n]
    if not everything:
        gifts = [i for i in gifts if not i["hidden"]]
        ideas = [i for i in ideas if not i["hidden"]]
        for i in gifts:
            if i["source"] in stores and i["needed"]:
                stores[i["source"]]["count"] += 1
    return gifts, ideas, list(stores.values()), cache.get("updated")


def countdown(cfg):
    try:
        d = datetime.strptime(cfg["event_date"], "%Y-%m-%d").date()
    except ValueError:
        return None
    n = (d - date.today()).days
    label = d.strftime("%B ") + f"{d.day}, {d.year}"
    return {"label": label, "days": n if cfg["countdown"] and n >= 0 else None}


def party_colors(cfg):
    c, p = cfg["celebrate"], brand.palette(cfg)
    if c["colors"] == "custom":
        return c["color1"], c["color2"]
    return themes.PARTY_COLORS[c["colors"]][1] or (p["accent"], p["accent2"])


def theme_vars(cfg):
    t, look = themes.THEMES[cfg["look"]["theme"]], cfg["look"]
    v = {k.replace("_", "-"): c for k, c in brand.palette(cfg).items()}
    p, g = brand.palette(cfg), look["gradient"]
    v["page-ink"], v["page-muted"] = p["ink"], p["muted"]
    if g["on"]:
        stops = (g["from"], g["via"], g["to"])
        v["page"] = (f"radial-gradient(circle at 50% 0,{','.join(stops)})" if g["shape"] == "radial" else f"linear-gradient({g['angle']}deg,{','.join(stops)})")
        v["page-ink"] = themes.readable(stops, p["ink"])
        v["page-muted"] = themes.readable(stops, p["muted"], v["page-ink"])
    c1, c2 = party_colors(cfg)
    v |= {"party": c1, "party2": c2, "party-ink": themes.readable((c1,), "#ffffff")}
    v["radius"] = f"{t['radius']}px"
    v["font-head"] = themes.FONTS[look["font_head"] or t["font_head"]][1]
    v["font-body"] = themes.FONTS[look["font_body"] or t["font_body"]][1]
    return ";".join(f"--{k}:{x}" for k, x in v.items())


def page(cfg, preview=False):
    gifts, ideas, stores, updated = demo.items(cfg) if DEMO and not cfg["sources"] else collect(cfg)
    needed = [i for i in gifts if i["needed"]]
    done = [i for i in gifts if not i["needed"]]
    needed.sort(key=lambda i: (not i["must_have"], bool(i.get("fund"))))
    occ = themes.OCCASIONS[cfg["occasion"]]
    details = [(label, cfg["details"][k]) for k, label, _ in occ["fields"] if cfg["details"].get(k)]
    groups = {}
    for i in needed:
        groups.setdefault(i["group"], []).append(i)
    # Categories holding wanted gifts first, then the fullest; funds and leftovers close the page.
    last = {"More gifts": 1, "Funds & gift cards": 2}
    groups = dict(sorted(groups.items(), key=lambda kv: (last.get(kv[0], 0), -sum(i["must_have"] for i in kv[1]), -len(kv[1]), kv[0])))
    categories = sorted(groups)
    # Headings over one or two gifts each leave the page mostly empty, so short lists run together.
    if not cfg["options"]["group"] or (len(needed) / max(len(groups), 1) < 3 and cfg["look"]["layout"] != "checklist"):
        groups = {"": needed}
    t = themes.THEMES[cfg["look"]["theme"]]
    return render_template(
        "public.html", cfg=cfg, look=cfg["look"], opt=cfg["options"], brand=cfg["brand"], groups=groups, categories=categories, details=details, date_label=cfg["date_label"] or occ["when"], thanks=cfg["thanks"] or occ["thanks"], needed=needed, done=done, ideas=ideas,
        stores=stores, updated=updated, when=countdown(cfg), vars=Markup(theme_vars(cfg)), bg=brand.palette(cfg)["bg"], logo_wh=brand.picture_size(cfg["brand"]["logo"]), pattern=t["pattern"] if cfg["look"]["pattern"] else "none",
        mark=Markup(brand.mark(cfg, on=[cfg["look"]["gradient"][k] for k in ("from", "via", "to")] if cfg["look"]["gradient"]["on"] and cfg["look"]["header"] not in ("banner", "cover") else ())), version=brand.version(cfg), preview=preview,
        party=cfg["celebrate"], party_key=hashlib.sha1(repr(cfg["celebrate"]).encode()).hexdigest()[:10], play=request.args.get("play", "") if preview else "auto",
        css=Markup(cfg["look"]["css"].replace("</", "<\\/")) if preview else "",
        css_version=hashlib.sha1(cfg["look"]["css"].encode()).hexdigest()[:8] if cfg["look"]["css"].strip() else "")


# ------------------------------------------------------------------ sign-in
def via_proxy():
    return bool(PROXY_SECRET and hmac.compare_digest(request.headers.get("X-RegistryBoard-Proxy", "").encode(), PROXY_SECRET.encode())
                and request.headers.get(PROXY_USER_HEADER))


def is_admin(cfg):
    # Tied to the password hash, so changing the password signs everyone else out.
    return via_proxy() or auth.still_allowed(session.get("oidc")) or bool(not auth.ONLY and cfg["admin"] and session.get("admin") == cfg["admin"][-16:])


def throttled(kind):
    """Counted per sign-in form, so guests mistyping their password can't lock the admin out."""
    now, who = time.time(), (kind, request.remote_addr)
    if len(fails) > 5000:
        fails.clear()
    fails[who] = [t for t in fails.get(who, []) if now - t < 900]
    return len(fails[who]) >= 10


def failed(kind):
    fails.setdefault((kind, request.remote_addr), []).append(time.time())


@app.before_request
def gate():
    ep = request.endpoint or ""
    if ep in ("health", "static", "favicon_svg", "favicon", "icon_png", "fonts", "oidc_login", "oidc_callback"):
        return None
    cfg = config.load()
    request.cfg = cfg
    if not cfg["admin"]:
        if auth.ONLY and not auth.still_allowed(session.get("oidc")):
            return redirect(url_for("oidc_login"))
        return None if ep == "setup" else redirect(url_for("setup"))
    if ep == "setup":
        return redirect(url_for("admin"))
    if ep.startswith("admin") or ep.startswith("api_"):
        if not is_admin(cfg):
            return (jsonify(error="Sign in again"), 401) if ep.startswith("api_") else redirect(url_for("login"))
        if request.method != "GET" and not hmac.compare_digest(request.headers.get("X-CSRF", "").encode(), session.get("csrf", "-").encode()):
            return jsonify(error="This page is out of date. Reload it and try again"), 403
        return None
    if cfg["guest"] and ep in ("home", "upload", "custom_css", "share") and not is_admin(cfg) and session.get("guest") != cfg["guest"][-16:]:
        return render_template("gate.html", kind="guest", cfg=cfg, vars=Markup(theme_vars(cfg)), error="", version=brand.version(cfg)), 401
    return None


@app.after_request
def headers(r):
    r.headers.setdefault("Content-Security-Policy",
                         "default-src 'self'; img-src 'self' https: http: data:; style-src 'self' 'unsafe-inline' https:; "
                         "font-src 'self' https: data:; script-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'self'")
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Referrer-Policy"] = "no-referrer"
    if getattr(request, "cfg", config.DEFAULT)["options"]["hide_from_search"]:
        r.headers["X-Robots-Tag"] = "noindex, nofollow"
    if r.mimetype in ("text/html", "application/json"):
        r.headers["Cache-Control"] = "no-store"
    return r


@app.route("/setup", methods=["GET", "POST"])
def setup():
    cfg, error = request.cfg, ""
    sso = auth.still_allowed(session.get("oidc"))  # signed in with the provider: a password is optional
    if SETUP_TOKEN and not sso and (throttled("setup") or not hmac.compare_digest(request.args.get("token", "").encode(), SETUP_TOKEN.encode())):
        failed("setup")
        return Response("Setup is locked. Open /setup?token=... with the SETUP_TOKEN from the container settings.\n", status=403, mimetype="text/plain")
    exists = os.path.exists(config.path("config.json"))
    if request.method == "POST":
        f = request.form
        pw = f.get("password", "")
        if len(pw) < 8 and not (sso and not pw):
            error = "Use at least 8 characters for the password."
        elif pw != f.get("password2", ""):
            error = "The two passwords don't match."
        else:
            if not exists:
                occ = f.get("occasion") if f.get("occasion") in themes.OCCASIONS else "other"
                cfg = config.merge(cfg, starter(occ, f.get("theme", "")))
                cfg = config.merge(cfg, {"title": f.get("title") or cfg["title"], "event_date": f.get("event_date", ""), "brand": {"initials": f.get("initials", "")}})
                cfg["sources"] = config.clean_sources([{"url": u, "kind": "ideas" if "pinterest." in u else "registry"} for u in f.get("urls", "").split()])
            cfg["admin"] = generate_password_hash(pw or secrets.token_hex(32))
            config.save(cfg)
            sign_in(cfg)
            wake.set()
            return redirect(url_for("admin"))
    return render_template("setup.html", occasions=themes.OCCASIONS, themes=themes.THEMES, error=error, form=request.form, reset=exists, sso=sso,
                           sso_name=auth.NAME if auth.on() else "", urls=os.environ.get("REGISTRY_URLS", "").replace(",", "\n").replace(" ", "\n"))


def starter(occ, theme=""):
    """Suggested wording and look for an occasion."""
    o = themes.OCCASIONS[occ]
    return {"occasion": occ, "title": o["title"], "subtitle": o["subtitle"], "message": o["message"], "brand": {"emoji": o["emoji"]}, "favicon": {"emoji": o["emoji"]},
            "look": {"theme": theme or o["theme"], "layout": o["layout"]}, "options": {"buy_label": o["buy"]}}


def sign_in(cfg):
    session.permanent = True
    session["admin"], session["csrf"] = cfg["admin"][-16:], secrets.token_hex(16)


@app.route("/login", methods=["GET", "POST"])
def login():
    cfg, error = request.cfg, ""
    if is_admin(cfg):
        return redirect(url_for("admin"))
    if auth.ONLY:
        return redirect(url_for("oidc_login"))
    if request.method == "POST":
        if throttled("admin"):
            error = "Too many tries. Wait 15 minutes."
        elif check_password_hash(cfg["admin"], request.form.get("password", "")):
            sign_in(cfg)
            return redirect(url_for("admin"))
        else:
            failed("admin")
            error = "That password isn't right."
    return render_template("gate.html", kind="admin", cfg=cfg, vars=Markup(theme_vars(cfg)), error=error, version=brand.version(cfg), sso=auth.NAME if auth.on() else ""), 401 if error else 200


@app.get("/auth/login")
def oidc_login():
    if not auth.on():
        abort(404)
    try:
        return redirect(auth.start(session, callback_url()))
    except auth.AuthError as e:
        return auth_failed(str(e))


@app.get("/auth/callback")
def oidc_callback():
    if not auth.on():
        abort(404)
    try:
        who = auth.finish(session, request.args, callback_url())
    except auth.AuthError as e:
        return auth_failed(str(e))
    session.clear()
    session.permanent = True
    session["oidc"], session["csrf"] = who, secrets.token_hex(16)
    return redirect(url_for("admin"))


def callback_url():
    base = os.environ.get("PUBLIC_URL", "").rstrip("/")
    return base + "/auth/callback" if base else url_for("oidc_callback", _external=True)


def auth_failed(msg):
    log.warning("sign-in: %s", msg)
    cfg = config.load()
    return render_template("gate.html", kind="failed", cfg=cfg, vars=Markup(theme_vars(cfg)), error=msg, version=brand.version(cfg), sso=auth.NAME, only=auth.ONLY), 403


@app.post("/enter")
def enter():
    cfg = request.cfg
    if throttled("guest"):
        error = "Too many tries. Wait 15 minutes."
    elif not cfg["guest"] or check_password_hash(cfg["guest"], request.form.get("password", "")):
        session.permanent = True
        session["guest"] = cfg["guest"][-16:]
        return redirect(url_for("home"))
    else:
        failed("guest")
        error = "That password isn't right."
    return render_template("gate.html", kind="guest", cfg=cfg, vars=Markup(theme_vars(cfg)), error=error, version=brand.version(cfg)), 401


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# ------------------------------------------------------------------ public
@app.get("/")
def home():
    return page(request.cfg)


@app.get("/custom.css")
def custom_css():
    return Response(request.cfg["look"]["css"], mimetype="text/css")


@app.get("/fonts.css")
def fonts():
    return Response(themes.font_css("static/fonts/"), mimetype="text/css", headers={"Cache-Control": "public, max-age=86400"})


@app.get("/uploads/<name>")
def upload(name):
    if not config.UPLOAD_RE.match(name):
        abort(404)
    r = send_from_directory(config.UPLOADS, name, max_age=31536000)
    r.headers["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; img-src data:; sandbox"
    return r


@app.get("/critter/<name>.svg")
def critter(name):
    if name not in CRITTERS:
        abort(404)
    return Response(CRITTERS[name][1], mimetype="image/svg+xml", headers={"Cache-Control": "public, max-age=86400"})


@app.get("/favicon.svg")
def favicon_svg():
    kind, src = brand.icon_source(config.load())
    if kind == "file":
        return redirect(url_for("icon_png"))
    return Response(src, mimetype="image/svg+xml")


@app.get("/favicon.ico")
def favicon():
    return icon_png()


@app.get("/icon.png")
def icon_png():
    cfg = config.load()
    if scrape.BROWSER.locked() and not os.path.exists(config.path(f"generated/icon-{brand.version(cfg)}.png")):
        return Response(status=503, headers={"Retry-After": "60"})  # Chromium is busy reading a store
    return send_file(brand.png_icon(config.load()), mimetype="image/png", max_age=3600)


@app.get("/share.png")
def share():
    if scrape.BROWSER.locked() and not os.path.exists(config.path(f"generated/share-{brand.version(request.cfg)}.png")):
        return Response(status=503, headers={"Retry-After": "60"})
    return send_file(brand.share_image(request.cfg), mimetype="image/png", max_age=3600)


@app.get("/robots.txt")
def robots():
    # The page itself stays crawlable: search engines have to read it to see noindex, and chat apps to make a preview.
    return Response("User-agent: *\nDisallow: /admin\nDisallow: /api/\n", mimetype="text/plain")


@app.get("/health")
def health():
    return jsonify(ok=True, version=VERSION)


# ------------------------------------------------------------------ admin
@app.get("/admin")
def admin():
    session.setdefault("csrf", secrets.token_hex(16))
    return render_template("admin.html", csrf=session["csrf"], version=VERSION, icon=brand.version(request.cfg), boot={
        "themes": themes.THEMES, "layouts": themes.LAYOUTS, "headers": themes.HEADERS, "marks": themes.MARKS, "occasions": themes.OCCASIONS,
        "starters": {k: starter(k) for k in themes.OCCASIONS}, "sso": {"on": auth.on(), "name": auth.NAME, "only": auth.ONLY, "user": (session.get("oidc") or {}).get("name", "")},
        "effects": themes.EFFECTS, "amounts": themes.AMOUNTS, "sounds": themes.SOUNDS, "ribbons": themes.RIBBONS, "popups": themes.POPUPS, "critters": {k: v[0] for k, v in CRITTERS.items()},
        "partyColors": themes.PARTY_COLORS, "gradients": themes.GRADIENTS, "parties": themes.PARTIES,
        "fonts": {k: v[:2] for k, v in themes.FONTS.items()}, "stores": sorted({s[1] for s in scrape.STORES.values()} - {"Pinterest"}),
        **state(request.cfg)})


def state(cfg):
    gifts, ideas, _, updated = collect(cfg, everything=True)
    cache = config.read("cache.json", {"sources": {}})["sources"]
    status = {}
    for s in cfg["sources"]:
        r = cache.get(s["id"], {})
        status[s["id"]] = {"store": scrape.store_of(s["url"])[1], "count": len(r.get("items", [])), "needed": sum(bool(i["needed"]) for i in r.get("items", [])),
                           **{k: r.get(k) for k in ("method", "qty_known", "error", "ok", "checked")}}
    safe = {k: v for k, v in cfg.items() if k not in ("admin", "guest")}
    keep = ("id", "title", "image", "price", "store_name", "group", "category", "needed", "requested", "purchased", "hidden", "must_have", "manual")
    return {"cfg": safe, "guest_locked": bool(cfg["guest"]), "status": status, "running": running.is_set(), "updated": updated,
            "items": [{k: i.get(k) for k in keep} for i in gifts + ideas]}


def malformed():
    abort(make_response(jsonify(error="That request wasn't in the right format."), 400))


def json_body():
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else malformed()


def edited(cfg, body):
    cfg = config.merge(cfg, body)
    try:
        if "sources" in body:
            cfg["sources"] = config.clean_sources(body["sources"], cfg["sources"])
        if "manual" in body:
            cfg["manual"] = config.clean_manual(body["manual"])
        if "overrides" in body:
            cfg["overrides"] = config.clean_overrides(body["overrides"])
    except (AttributeError, TypeError, ValueError):
        log.warning("couldn't use the settings that were sent", exc_info=True)
        malformed()
    return cfg


@app.get("/api/state")
def api_state():
    return jsonify(state(request.cfg))


@app.post("/api/save")
def api_save():
    body = json_body()
    with config.LOCK:
        old = config.load()
        new = edited(copy.deepcopy(old), body)
        config.save(new)
    if [(s["url"], s["reader"], s["selectors"]) for s in new["sources"]] != [(s["url"], s["reader"], s["selectors"]) for s in old["sources"]]:
        running.set()
        wake.set()
    return jsonify(state(new))


@app.post("/api/refresh")
def api_refresh():
    running.set()
    wake.set()
    return jsonify(ok=True)


@app.post("/api/test")
def api_test():
    src = next(iter(edited(config.DEFAULT, {"sources": [json_body()]})["sources"]), None)
    if not src:
        return jsonify(error="Enter a full web address starting with https://"), 400
    try:
        r = scrape.read(src)
    except scrape.ReadError as e:
        return jsonify(error=str(e)), 422
    except Exception as e:
        return jsonify(error=f"The page didn't load ({type(e).__name__})."), 422
    return jsonify(store=scrape.store_of(src["url"])[1], count=len(r["items"]), method=r["method"], qty_known=r["qty_known"],
                   items=[{k: i[k] for k in ("title", "image", "price", "requested", "purchased")} for i in r["items"][:6]])


@app.post("/api/preview")
def api_preview():
    previews[session["csrf"]] = edited(copy.deepcopy(request.cfg), json_body())
    while len(previews) > 20:
        previews.pop(next(iter(previews)))
    return jsonify(ok=True)


@app.get("/admin/preview")
def admin_preview():
    return page(previews.get(session.get("csrf"), request.cfg), preview=True)


@app.post("/api/upload")
def api_upload():
    f = request.files.get("file")
    data = f.read() if f else b""
    head = data[:600].lstrip().lower()
    if head.startswith((b"<svg", b"<?xml")) and b"<svg" in data[:4000].lower():
        ext = "svg"
    else:
        from PIL import Image, ImageOps
        try:
            im = Image.open(io.BytesIO(data))
            ext = {"PNG": "png", "JPEG": "jpg", "WEBP": "webp", "GIF": "gif", "ICO": "ico"}[im.format]
            if ext in ("jpg", "png", "webp") and (max(im.size) > 2000 or im.getexif()):  # also drops GPS data from phone photos
                fmt, icc = im.format, im.info.get("icc_profile")
                im = ImageOps.exif_transpose(im)
                im.thumbnail((2000, 2000))
                im.info.pop("exif", None)
                out = io.BytesIO()
                im.save(out, fmt, quality=86, icc_profile=icc) if ext != "png" else im.save(out, fmt, icc_profile=icc)
                data = out.getvalue()
        except Exception:
            return jsonify(error="Use a PNG, JPG, WebP, GIF, ICO or SVG picture."), 400
    name = f"{hashlib.sha256(data).hexdigest()[:16]}.{ext}"
    os.makedirs(config.UPLOADS, exist_ok=True)
    with open(os.path.join(config.UPLOADS, name), "wb") as out:
        out.write(data)
    return jsonify(name=name, url=url_for("upload", name=name))


@app.post("/api/password")
def api_password():
    b = json_body()
    pw, current = b.get("password") or "", b.get("current") or ""
    if not isinstance(pw, str) or not isinstance(current, str):
        malformed()
    with config.LOCK:  # so a save at the same moment can't undo this
        cfg = config.load()
        if b.get("kind") == "guest":
            cfg["guest"] = generate_password_hash(pw) if pw else ""
        else:
            if not via_proxy() and not auth.still_allowed(session.get("oidc")) and not check_password_hash(cfg["admin"], current):
                return jsonify(error="The current password isn't right."), 400
            if len(pw) < 8:
                return jsonify(error="Use at least 8 characters."), 400
            cfg["admin"] = generate_password_hash(pw)
            if "oidc" not in session:
                session["admin"] = cfg["admin"][-16:]
        config.save(cfg)
    return jsonify(ok=True, guest_locked=bool(cfg["guest"]))


def create():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    app.secret_key = config.secret()
    threading.Thread(target=loop, daemon=True).start()
    return app


if __name__ == "__main__":
    from waitress import serve
    create()
    log.info("RegistryBoard %s listening on port 8080", VERSION)
    serve(app, **SERVER)
