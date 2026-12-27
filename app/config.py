"""Settings and cache files. Everything lives as JSON in the data folder."""
import copy, json, os, re, secrets, threading, uuid
from .critters import CRITTERS
from .themes import AMOUNTS, COLOR_KEYS, EFFECTS, FIELD_KEYS, FONTS, HEADERS, LAYOUTS, MARKS, OCCASIONS, PARTY_COLORS, POPUPS, RIBBONS, SOUNDS, THEMES

DATA = os.environ.get("DATA_DIR", "/data")
UPLOADS = os.path.join(DATA, "uploads")
LOCK = threading.RLock()

DEFAULT = {
    "version": 1, "admin": "", "guest": "",
    "title": "Our Gift Registry", "subtitle": "", "message": "", "footer": "",
    "occasion": "other", "event_date": "", "date_label": "", "countdown": True, "details": {}, "thanks": "", "badge": "",
    "brand": {"mode": "monogram", "initials": "", "mark": "ring", "emoji": "🎁", "logo": "", "logo_size": 120, "show_title": True},
    "favicon": {"mode": "auto", "emoji": "🎁", "file": ""},
    "look": {"theme": "nursery", "layout": "cards", "header": "centered", "colors": {}, "font_head": "", "font_body": "",
             "photo": "", "pattern": True, "css": "",
             "gradient": {"on": False, "from": "#ffe3ec", "via": "#fff5f7", "to": "#ffd0e0", "angle": 160, "shape": "linear"}},
    "celebrate": {"effect": "none", "amount": "normal", "colors": "theme", "color1": "#c93a70", "color2": "#ffc4d8", "sound": "none", "once": True,
                  "ribbon": {"style": "none", "text": "", "cards": False},
                  "popup": {"kind": "none", "tease": "", "heading": "", "text": "", "button": "", "emoji": "🎁", "photo": "", "critter": "mossling", "name": ""}},
    "options": {"refresh_minutes": 60, "show_prices": True, "show_stores": True, "show_purchased": False, "show_filters": True,
                "group": True, "hide_from_search": True, "buy_label": "Buy from registry", "ideas_title": "Ideas we love"},
    "sources": [], "manual": [], "overrides": {},
}
ENUMS = {("look", "theme"): THEMES, ("look", "layout"): LAYOUTS, ("look", "header"): HEADERS, ("brand", "mark"): MARKS,
         ("brand", "mode"): ("monogram", "logo", "emoji", "text"), ("favicon", "mode"): ("auto", "monogram", "emoji", "upload"),
         ("occasion",): OCCASIONS}
ENUMS |= {("celebrate", "effect"): EFFECTS, ("celebrate", "amount"): AMOUNTS, ("celebrate", "colors"): PARTY_COLORS, ("celebrate", "sound"): SOUNDS,
          ("celebrate", "ribbon", "style"): RIBBONS, ("celebrate", "popup", "kind"): POPUPS, ("celebrate", "popup", "critter"): CRITTERS, ("look", "gradient", "shape"): ("linear", "radial")}
RANGES = {"refresh_minutes": (15, 1440), "logo_size": (40, 320), "angle": (0, 360)}
HEX = re.compile(r"#[0-9a-fA-F]{6}")
LIMITS = {("look", "css"): 100_000, ("message",): 4000, ("footer",): 1000}
SELECTORS = ("item", "title", "price", "image", "link", "requested", "purchased")
UPLOAD_RE = re.compile(r"^[a-f0-9]{16}\.(png|jpg|webp|gif|ico|svg)$")


def path(name):
    return os.path.join(DATA, name)


def read(name, default):
    try:
        with open(path(name), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return copy.deepcopy(default)


def write(name, obj):
    os.makedirs(DATA, exist_ok=True)
    tmp = path(name) + ".tmp"
    with LOCK:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path(name))


def web(url):
    url = str(url or "").strip()[:2000]
    return url if re.match(r"https?://[^\s/]", url, re.I) else ""


def merge(base, new, at=()):
    """Copy only known keys of the right type from `new`; bad values keep the old one."""
    out = copy.deepcopy(base)
    if not isinstance(new, dict):
        return out
    ref = DEFAULT
    for k in at:
        ref = ref[k]
    for k, d in ref.items():
        if k not in new or (not at and k in ("version", "admin", "guest", "sources", "manual", "overrides")):
            continue
        v, here = new[k], at + (k,)
        if here == ("details",):
            out[k] = {f: str(x).strip()[:300] for f, x in v.items() if f in FIELD_KEYS and str(x or "").strip()} if isinstance(v, dict) else {}
        elif here == ("look", "colors"):
            out[k] = {c: x for c, x in v.items() if c in COLOR_KEYS and re.fullmatch(r"#[0-9a-fA-F]{6}", str(x))} if isinstance(v, dict) else {}
        elif isinstance(d, dict):
            out[k] = merge(out.get(k, d), v, here)
        elif isinstance(d, bool):
            out[k] = bool(v)
        elif isinstance(d, int):
            try:
                lo, hi = RANGES[k]
                out[k] = min(max(int(v), lo), hi)
            except (TypeError, ValueError):
                pass
        else:
            v = str(v if v is not None else "")[:LIMITS.get(here, 300)]
            if here in ENUMS and v not in ENUMS[here]:
                continue
            if (at == ("look", "gradient") and k in ("from", "via", "to") or k in ("color1", "color2")) and not HEX.fullmatch(v):
                continue
            if k in ("font_head", "font_body") and v and v not in FONTS:
                continue
            if k in ("logo", "photo", "file") and v and not UPLOAD_RE.match(v):
                continue
            if k == "event_date" and v and not re.fullmatch(r"\d{4}-\d\d-\d\d", v):
                continue
            out[k] = v.strip() if k != "css" else v
    return out


def clean_sources(rows, old=()):
    known, out, seen = {s["id"] for s in old}, [], set()
    for r in rows if isinstance(rows, list) else []:
        url = web(r.get("url"))
        if not url or url in seen:
            continue
        seen.add(url)
        out.append({"id": r["id"] if r.get("id") in known else uuid.uuid4().hex[:10], "url": url,
                    "name": str(r.get("name") or "").strip()[:60],
                    "kind": "ideas" if r.get("kind") == "ideas" else "registry",
                    "reader": r["reader"] if r.get("reader") in ("auto", "selectors", "link") else "auto",
                    "selectors": {k: str((r.get("selectors") or {}).get(k) or "")[:200] for k in SELECTORS}})
    return out[:40]


def clean_manual(rows):
    out = []
    for r in rows if isinstance(rows, list) else []:
        title = str(r.get("title") or "").strip()[:240]
        if not title:
            continue
        n = lambda k, d: max(0, min(int(r.get(k) or d), 999)) if str(r.get(k) or d).isdigit() else d
        img = str(r.get("image") or "")
        out.append({"id": r["id"] if re.fullmatch(r"manual:[a-f0-9]{10}", str(r.get("id"))) else "manual:" + uuid.uuid4().hex[:10],
                    "title": title, "url": web(r.get("url")), "image": img if UPLOAD_RE.match(img) else web(img),
                    "price": str(r.get("price") or "").strip()[:30], "category": str(r.get("category") or "").strip()[:60],
                    "requested": max(n("requested", 1), 1), "purchased": n("purchased", 0)})
    return out[:500]


def clean_overrides(o):
    out = {}
    for k, v in (o.items() if isinstance(o, dict) else ()):
        if isinstance(v, dict):
            row = {f: True for f in ("hidden", "must") if v.get(f)}
            row |= {f: str(v[f]).strip()[:120] for f in ("title", "category") if str(v.get(f) or "").strip()}
            if row:
                out[str(k)[:120]] = row
    return out


def load():
    raw = read("config.json", {})
    cfg = merge(DEFAULT, raw)
    for k in ("admin", "guest"):
        cfg[k] = raw.get(k, "")
    cfg["sources"], cfg["manual"], cfg["overrides"] = raw.get("sources", []), raw.get("manual", []), raw.get("overrides", {})
    return cfg


def save(cfg):
    write("config.json", cfg)


def secret():
    p = path("secret.key")
    try:
        with open(p, encoding="ascii") as f:
            return f.read()
    except FileNotFoundError:
        os.makedirs(DATA, exist_ok=True)
        s = secrets.token_hex(32)
        with os.fdopen(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            f.write(s)
        return s
