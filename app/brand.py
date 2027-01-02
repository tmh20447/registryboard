"""Monograms, favicons and the link-preview picture, all drawn as SVG.

Browsers get the SVG directly. PNG copies (phone home screens, link previews) are made with the
same Chromium that reads the stores, then cached until the branding changes.
"""
import base64, functools, hashlib, html, io, math, os
from . import config, themes

HERE = os.path.dirname(os.path.abspath(__file__))
E = html.escape


def initials(cfg):
    s = cfg["brand"]["initials"].strip()
    if s:
        return s[:5]
    words = [w for w in cfg["title"].replace("&", " ").split() if w[0].isalnum() and w.lower() not in ("our", "the", "registry", "list", "wish", "gift", "baby", "wedding", "and", "of")]
    return "".join(w[0] for w in words[:2]).upper() or "♥"


def palette(cfg):
    t = themes.THEMES[cfg["look"]["theme"]]
    return {k: cfg["look"]["colors"].get(k) or t[k] for k in themes.COLOR_KEYS}


def head_font(cfg):
    return cfg["look"]["font_head"] or themes.THEMES[cfg["look"]["theme"]]["font_head"]


def embed(font):
    label, _, files = themes.FONTS[font]
    out = ""
    for w, f in files:
        with open(os.path.join(HERE, "static/fonts", f + ".woff2"), "rb") as fh:
            out += f"@font-face{{font-family:'{label}';font-weight:{w};src:url(data:font/woff2;base64,{base64.b64encode(fh.read()).decode()})}}"
    return f"<style>{out}</style>"


def mark(cfg, solid=False, standalone=False, on=()):
    """The monogram. `solid` puts it on a filled tile so it reads at 16 px."""
    p, text, style = palette(cfg), initials(cfg), cfg["brand"]["mark"]
    a, a2 = (p["accent_ink"], p["accent_ink"]) if solid else (p["accent"], p["accent2"])
    if on:  # drawn on a gradient: keep the theme's colours only where they show up
        a, a2 = (c if min(themes.contrast(c, s) for s in on) >= 3 else themes.readable(on, p["ink"]) for c in (a, a2))
    font = "caveat" if style == "script" else head_font(cfg)
    n = max(len(text), 1)
    width = {"ring": 52, "wreath": 50, "crest": 54, "stacked": 78, "script": 84, "block": 70}[style]
    if solid:
        width = 80
    size = min(width / (0.66 * n), 62 if solid else 46)
    y = 50 + size * 0.34

    def t(x=50, yy=y, sz=size, s=text, fill=a, w=700):
        return (f'<text x="{x}" y="{yy:.1f}" text-anchor="middle" font-size="{sz:.1f}" font-weight="{w}" fill="{fill}" '
                f'style="font-family:{E(themes.FONTS[font][1])}">{E(s)}</text>')
    if solid:
        body = f'<rect width="100" height="100" rx="22" fill="{p["accent"]}"/>' + t()
    elif style == "ring":
        body = f'<circle cx="50" cy="50" r="47" fill="none" stroke="{a}" stroke-width="1.6"/><circle cx="50" cy="50" r="42.5" fill="none" stroke="{a2}" stroke-width=".9"/>' + t()
    elif style == "crest":
        body = f'<path d="M50 4C64 11 78 13 92 13V48C92 72 74 88 50 97C26 88 8 72 8 48V13C22 13 36 11 50 4Z" fill="none" stroke="{a}" stroke-width="2"/><path d="M50 11C62 17 74 19 86 19V48C86 68 70 82 50 90C30 82 14 68 14 48V19C26 19 38 17 50 11Z" fill="none" stroke="{a2}" stroke-width=".9"/>' + t(yy=y - 2)
    elif style == "stacked":
        body = t(yy=y - 5) + f'<path d="M20 78H42M58 78H80" stroke="{a2}" stroke-width="1.6"/><path d="M50 73l5 5-5 5-5-5z" fill="{a2}"/>'
    elif style == "script":
        body = t(yy=y - 2, sz=min(size * 1.35, 66)) + f'<path d="M18 76C36 68 58 86 82 73" fill="none" stroke="{a2}" stroke-width="2" stroke-linecap="round"/>'
    elif style == "block":
        body = f'<rect x="6" y="6" width="88" height="88" fill="{a}"/>' + t(fill=themes.readable((a,), p["accent_ink"]))
    else:  # wreath
        leaves = "".join(
            f'<ellipse cx="50" cy="{7 + (i % 2) * 4}" rx="2.6" ry="6.4" fill="{a2 if i % 3 else a}" transform="rotate({deg} 50 50) rotate({35 if deg < 180 else -35} 50 {7 + (i % 2) * 4})"/>'
            for i, deg in enumerate(range(22, 340, 13)))
        body = f'<circle cx="50" cy="50" r="40" fill="none" stroke="{a2}" stroke-width=".8" stroke-dasharray="230 22" transform="rotate(-75 50 50)"/>' + leaves + t()
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" role="img" aria-label="{E(text)}">'
            f'{embed(font) if standalone else ""}{body}</svg>')


def emoji_svg(e):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><text x="50" y="52" font-size="84" text-anchor="middle" '
            f'dominant-baseline="central" style="font-family:\'Apple Color Emoji\',\'Segoe UI Emoji\',\'Noto Color Emoji\',sans-serif">{E(e)}</text></svg>')


def icon_source(cfg):
    """('svg', markup) or ('file', upload name)"""
    f, b = cfg["favicon"], cfg["brand"]
    mode = f["mode"]
    if mode == "auto":
        mode = {"logo": "upload", "emoji": "emoji"}.get(b["mode"], "monogram")
        file, emoji = b["logo"], b["emoji"]
    else:
        file, emoji = f["file"], f["emoji"]
    if mode == "upload" and file and os.path.exists(os.path.join(config.UPLOADS, file)):
        return "file", file
    return ("svg", emoji_svg(emoji or "🎁")) if mode == "emoji" else ("svg", mark(cfg, solid=True, standalone=True))


def version(cfg):
    kind, src = icon_source(cfg)
    return hashlib.sha1(f"{kind}{src}{cfg['title']}{cfg['subtitle']}{cfg['brand']}{palette(cfg)}{cfg['look']['photo']}{head_font(cfg)}".encode()).hexdigest()[:10]


def shoot(markup, w, h):
    from .scrape import Browser
    with Browser(viewport={"width": w, "height": h}) as pg:
        pg.set_content(markup)
        pg.evaluate("document.fonts.ready.then(() => 1)")
        return pg.screenshot(type="png", omit_background=True)


def cached(name, make):
    d = config.path("generated")
    p = os.path.join(d, name)
    if not os.path.exists(p):
        data = make()
        os.makedirs(d, exist_ok=True)
        stem, ext = name.split("-")[0], name.rsplit(".", 1)[-1]
        for old in os.listdir(d):
            if old.startswith(stem + "-"):
                os.unlink(os.path.join(d, old))
        with open(p + ".tmp", "wb") as f:
            f.write(data)
        os.replace(p + ".tmp", p)
    return p


def data_uri(name):
    ext = name.rsplit(".", 1)[1]
    with open(os.path.join(config.UPLOADS, name), "rb") as f:
        return f"data:image/{ {'jpg': 'jpeg', 'svg': 'svg+xml', 'ico': 'x-icon'}.get(ext, ext)};base64,{base64.b64encode(f.read()).decode()}"


@functools.lru_cache(64)  # names are content hashes, so a size never goes stale
def _size(path):
    from PIL import Image
    with Image.open(path) as im:
        return im.size


def picture_size(name):
    """(width, height) of an uploaded picture so the page can hold its place, or None when that isn't certain."""
    try:
        return _size(os.path.join(config.UPLOADS, name)) if name.endswith((".png", ".jpg", ".webp", ".gif")) else None
    except OSError:
        return None


def png_icon(cfg):
    def make():
        kind, src = icon_source(cfg)
        if kind == "file" and not src.endswith(".svg"):
            from PIL import Image
            im = Image.open(os.path.join(config.UPLOADS, src)).convert("RGBA")
            side = max(im.size)
            sq = Image.new("RGBA", (side, side))
            sq.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
            out = io.BytesIO()
            sq.resize((256, 256)).save(out, "PNG")
            return out.getvalue()
        inner = f'<img src="{data_uri(src)}" style="width:256px;height:256px;object-fit:contain">' if kind == "file" else src
        return shoot(f'<style>*{{margin:0}}svg{{width:256px;height:256px;display:block}}</style>{inner}', 256, 256)
    return cached(f"icon-{version(cfg)}.png", make)


def share_image(cfg):
    def make():
        p, b = palette(cfg), cfg["brand"]
        photo = cfg["look"]["photo"]
        logo = f'<img src="{data_uri(b["logo"])}" style="max-width:300px;max-height:220px">' if b["mode"] == "logo" and b["logo"] else (
            emoji_svg(b["emoji"]) if b["mode"] == "emoji" else mark(cfg) if b["mode"] == "monogram" else "")
        side = f'<div style="width:480px;background:url({data_uri(photo)}) center/cover"></div>' if photo else ""
        f = themes.FONTS[head_font(cfg)]
        return shoot(embed(head_font(cfg)) + (embed("caveat") if b["mark"] == "script" else "") +
                     f'<body style="margin:0;display:flex;width:1200px;height:630px;background:{p["bg"]};color:{p["ink"]};font-family:{f[1]}">'
                     f'<style>svg{{width:200px;height:200px}}</style><div style="flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:28px;padding:50px;text-align:center">'
                     f'{logo}<div style="font-size:{72 if len(cfg["title"]) < 24 else 54}px;font-weight:700;line-height:1.1">{E(cfg["title"])}</div>'
                     f'<div style="font-size:30px;color:{p["muted"]}">{E(cfg["subtitle"][:90])}</div></div>{side}</body>', 1200, 630)
    return cached(f"share-{version(cfg)}.png", make)
