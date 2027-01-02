"""Store readers.

read(source) -> {"items": [...], "meta": {...}, "method": str, "qty_known": bool}

Amazon, Walmart and Pinterest have their own readers. Every other store goes through the
generic reader, which looks for the item list in the data the page loads, then in the page
itself. Per-source CSS selectors override it for stores it cannot work out alone.
"""
import gzip, hashlib, html, json, os, re, sys, threading, urllib.request, zlib
from urllib.parse import urljoin, urlparse

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/140.0 Safari/537.36")
BROWSER = threading.Lock()  # one Chromium at a time keeps memory use flat

STORES = {  # host fragment -> (key, display name, brand colour)
    "amazon.": ("amazon", "Amazon", "#ff9900"), "walmart.": ("walmart", "Walmart", "#0053e2"),
    "target.": ("target", "Target", "#cc0000"), "babylist.": ("babylist", "Babylist", "#e0567a"),
    "myregistry.": ("myregistry", "MyRegistry", "#00a5b5"), "zola.": ("zola", "Zola", "#0c6b6b"),
    "theknot.": ("theknot", "The Knot", "#d1446c"), "crateandbarrel.": ("crate", "Crate & Barrel", "#222222"),
    "potterybarnkids.": ("pbk", "Pottery Barn Kids", "#3f5f7f"), "potterybarn.": ("pb", "Pottery Barn", "#4a4a4a"),
    "williams-sonoma.": ("ws", "Williams Sonoma", "#5a6b3b"), "westelm.": ("westelm", "West Elm", "#444444"),
    "ikea.": ("ikea", "IKEA", "#0058a3"), "etsy.": ("etsy", "Etsy", "#d5641c"),
    "bestbuy.": ("bestbuy", "Best Buy", "#0046be"), "macys.": ("macys", "Macy's", "#e21a2c"),
    "bloomingdales.": ("bloomies", "Bloomingdale's", "#222222"), "buybuybaby.": ("bbb", "buybuy BABY", "#6b3fa0"),
    "bedbathandbeyond.": ("bedbath", "Bed Bath & Beyond", "#1f3f77"), "kohls.": ("kohls", "Kohl's", "#7b1f3a"),
    "homedepot.": ("homedepot", "Home Depot", "#f96302"), "lowes.": ("lowes", "Lowe's", "#012169"),
    "rei.": ("rei", "REI", "#2b5f3a"), "honeyfund.": ("honeyfund", "Honeyfund", "#e58a00"),
    "costco.": ("costco", "Costco", "#005daa"), "pinterest.": ("pinterest", "Pinterest", "#bd081c"),
}


class ReadError(RuntimeError):
    pass


def store_of(url):
    host = (urlparse(url).hostname or "").lower()
    dotted = "." + host
    for frag, info in STORES.items():
        if "." + frag in dotted:
            return info
    base = re.sub(r"^www\.", "", host)
    if re.fullmatch(r"[\d.]+", base):
        return "store", base, "#555555"
    parts = base.split(".")
    name = parts[-2] if len(parts) > 1 else base
    return re.sub(r"[^a-z0-9]", "", name) or "store", name.replace("-", " ").title(), "#555555"


def check_url(url):
    p = urlparse(url or "")
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ReadError("Enter a full web address starting with https://")
    return url


def uid(prefix, *parts):
    return prefix + ":" + hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:12]


def num(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return int(v)
    m = re.search(r"\d+", str(v).replace(",", ""))
    return int(m[0]) if m else None


CUR = r"(?:US|CA|AU|NZ)?[$£€¥]"
PRICE_RE = re.compile(rf"{CUR}\s?\d[\d,.]*\d|{CUR}\s?\d|\d[\d.,]*\s?(?:€|kr|zł)")


def price_str(v):
    if isinstance(v, bool) or v in (None, "", 0):
        return ""
    if isinstance(v, (int, float)):
        return f"${v:,.2f}"
    v = html.unescape(str(v)).strip()
    m = PRICE_RE.search(v)
    if m:
        return m[0].replace(" ", "")
    return f"${float(v):,.2f}" if re.fullmatch(r"\d+(\.\d+)?", v) else ""


def make(store, sid, title, image="", price="", want=1, got=0, link="", buy="", category="", **kw):
    want, got = max(int(want or 1), 1), max(int(got or 0), 0)
    return {"id": sid, "store": store, "title": html.unescape(title or "").strip()[:240],
            "image": image or "", "price": price or "", "category": category or "",
            "requested": want, "purchased": got, "needed": max(want - got, 0),
            "url": link or buy, "buy_url": buy or link, **kw}


# ------------------------------------------------------------------ page loading
def fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,*/*;q=0.8", "Accept-Encoding": "gzip, deflate"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body, enc = r.read(), r.headers.get("Content-Encoding", "")
    if enc == "gzip":
        body = gzip.decompress(body)
    elif enc == "deflate":
        body = zlib.decompress(body)
    return body.decode("utf-8", "ignore")


class Browser:
    """with Browser() as page: ... one short-lived Chromium page."""

    def __init__(self, **ctx):
        self.ctx = {"user_agent": UA, "locale": "en-US", "viewport": {"width": 1400, "height": 1800}, **ctx}

    def __enter__(self):
        from playwright.sync_api import sync_playwright
        BROWSER.acquire()
        try:
            self.pw = sync_playwright().start()
            self.b = self.pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
            return self.b.new_context(**self.ctx).new_page()
        except BaseException:
            self.__exit__()
            raise

    def __exit__(self, *a):
        for closer in (lambda: self.b.close(), lambda: self.pw.stop()):
            try:
                closer()
            except Exception:
                pass
        BROWSER.release()


def text_of(fragment):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", fragment, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", " | ", t))
    return re.sub(r"(\s*\|\s*)+", " | ", t).strip(" |")


def g1(pattern, s, default=""):
    m = re.search(pattern, s)
    return m[1] if m else default


# ------------------------------------------------------------------ Amazon
def amazon_pages(url):
    with Browser() as pg:
        pg.goto(url, wait_until="domcontentloaded", timeout=45000)
        pg.wait_for_timeout(2000)
        if "/baby-reg/" not in url and "/wedding/" not in url:  # wish lists load more on scroll
            last = -1
            for _ in range(40):
                n = pg.locator("li[data-itemid]").count()
                if n == last:
                    break
                last = n
                pg.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                pg.wait_for_timeout(1200)
            return pg.content()
        for _ in range(60):  # 30 items per scroll; an empty paginationKey marks the last page
            page = pg.content()
            keys = re.findall(r'"paginationKey":"([^"]*)"', page)
            if not keys or not keys[-1]:
                return page
            pg.evaluate("window.scrollTo(0, 0)")
            pg.wait_for_timeout(300)
            pg.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            pg.wait_for_timeout(1500)
    raise ReadError("Amazon did not finish loading every item")


def parse_amazon(page, url):
    base = "https://" + (urlparse(url).hostname or "www.amazon.com")
    items = []
    for c in re.split(r'<div class="aok-float-left" id="I', page)[1:]:
        c = c[:30000]
        asin, iid = g1(r'asin="([A-Z0-9]{10})"', c), g1(r'itemId="([^"]+)"', c)
        txt = text_of(c)
        m = re.search(r"(\d+)\s+of\s+(\d+)\s+Purchased", txt)
        got, want = (int(m[1]), int(m[2])) if m else (0, 1)
        title = next((s.strip() for s in txt[m.end():].split(" | ") if len(s.strip()) > 8), "") if m else ""
        price = g1(rf"Price, product page \| ({CUR}[\d,]+\.\d\d)", txt) or g1(rf"({CUR}[\d,]+\.\d\d)", txt)
        img = re.sub(r"\._[^/]*_\.(jpg|png)$", r"._AC_SL400_.\1",
                     g1(r'<img[^>]+src="(https://m\.media-amazon\.com/images/I/[^"]+)"', c))
        items.append(make("amazon", "amazon:" + (iid or asin), title or asin, img, price, want, got,
                          f"{base}/dp/{asin}" if asin else url, url,
                          g1(r'category="br-checklist-category-([^"]+)"', c).replace("-", " ").title(),
                          must_have="br-vv-item-card-header-must-have-text" in c,
                          group_gift="br-vv-item-action-group-gifting-box-inner" in c,
                          contributed=g1(rf"({CUR}[\d,]+(?:\.\d\d)?)[\s|]*contributed", txt)))
    k = page.find("br-cls-diaperfund-card")
    if k >= 0:
        c = page[k:k + 6000]
        items.append(make("amazon", "amazon:diaper-fund", "Diaper Fund",
                          g1(r'src="(https://m\.media-amazon\.com/images/[^"]+)"', c), "Any amount", 1, 0,
                          url, url, "Funds", group_gift=True, fund=True,
                          contributed=g1(rf"({CUR}[\d,]+(?:\.\d\d)?)\s*contributed", c)))
    if items:
        return items
    for m in re.finditer(r'<li[^>]+data-itemid="([^"]+)"(.*?)(?=<li[^>]+data-itemid=|</ul>)', page, re.S):  # wish lists
        iid, c = m[1], m[0]
        title = g1(r'id="itemName_[^"]*"[^>]*title="([^"]+)"', c) or g1(r'title="([^"]{6,})"', c)
        if not title:
            continue
        asin = g1(r"/dp/([A-Z0-9]{10})", c)
        want, got = num(g1(r'id="itemRequested_[^"]*"[^>]*>\s*([\d,]+)', c)), num(g1(r'id="itemPurchased_[^"]*"[^>]*>\s*([\d,]+)', c))
        items.append(make("amazon", "amazon:" + iid, title, g1(r'<img[^>]+src="([^"]+)"', c),
                          price_str(g1(rf'class="a-offscreen">\s*({CUR}[\d,.]+)', c)), want or 1, got or 0,
                          f"{base}/dp/{asin}" if asin else url, url))
    if not items and "captcha" in page.lower():
        raise ReadError("Amazon showed a robot check. It will be tried again at the next refresh")
    return items


def read_amazon(url):
    return {"items": parse_amazon(amazon_pages(url), url), "method": "Amazon reader", "qty_known": True}


# ------------------------------------------------------------------ Walmart
def walk(o, key):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == key:
                yield v
            yield from walk(v, key)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v, key)


def first(o, *paths):
    for p in paths:
        cur = o
        for k in p.split("."):
            if isinstance(cur, list) and k.isdigit():
                cur = cur[int(k)] if int(k) < len(cur) else None
            else:
                cur = cur.get(k) if isinstance(cur, dict) else None
            if cur is None:
                break
        if cur not in (None, ""):
            return cur
    return None


def parse_walmart(page, url):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
    if not m:
        raise ReadError("Walmart sent no item data, probably a robot check")
    data = json.loads(m[1])
    meta, items, seen = {}, [], set()
    reg = next(walk(data, "eventDateFormats"), None)
    if isinstance(reg, dict):
        meta["event_date"] = reg.get("monthDayYr")
    for g in next((g for g in walk(data, "itemGroups") if isinstance(g, list) and g), []):
        for it in g.get("items") or []:
            lid = it.get("listItemId") or first(it, "product.id")
            if not lid or lid in seen:
                continue
            seen.add(lid)
            p = it.get("product") or {}
            canon = p.get("canonicalUrl")
            link = "https://www.walmart.com" + canon if (canon or "").startswith("/") else canon or (
                f"https://www.walmart.com/ip/{p['usItemId']}" if p.get("usItemId") else url)
            items.append(make("walmart", f"walmart:{lid}", first(p, "name", "productName", "title") or "Walmart item",
                              first(p, "imageInfo.thumbnailUrl", "imageInfo.allImages.0.url", "image", "thumbnailUrl"),
                              price_str(first(p, "priceInfo.currentPrice.priceString", "priceInfo.currentPrice.price",
                                              "priceInfo.linePriceDisplay", "price")),
                              num(it.get("requestedQuantity")) or 1,
                              num(it.get("receivedQuantity")) or num(it.get("purchasedQuantity")) or 0,
                              link, url, p.get("departmentName")))
    if not items and '"itemCount":0' in page:
        meta["empty"] = True
    return {"items": items, "meta": meta, "method": "Walmart reader", "qty_known": True}


def read_walmart(url):
    return parse_walmart(fetch(url), url)


# ------------------------------------------------------------------ Pinterest (ideas)
def read_pinterest(url):
    pins, alts = {}, {}

    def take(o):
        if isinstance(o, dict):
            if o.get("type") == "pin" and o.get("id") and isinstance(o.get("images"), dict):
                im = o["images"]
                pick = im.get("474x") or im.get("736x") or im.get("orig") or next(iter(im.values()), {})
                pid = str(o["id"])
                pins.setdefault(pid, make("pinterest", "pin:" + pid, (o.get("grid_title") or o.get("title") or ""),
                                          (pick or {}).get("url", ""), link=f"https://www.pinterest.com/pin/{pid}/",
                                          w=num((pick or {}).get("width")), h=num((pick or {}).get("height"))))
            for v in o.values():
                take(v)
        elif isinstance(o, list):
            for v in o:
                take(v)

    def on_resp(r):
        if any(k in r.url for k in ("BoardSectionPinsResource", "BoardFeedResource")):
            try:
                take(r.json())
            except Exception:
                pass

    with Browser() as pg:
        pg.on("response", on_resp)
        pg.goto(url, wait_until="domcontentloaded", timeout=60000)
        pg.wait_for_timeout(6000)
        for _ in range(6):
            pg.mouse.wheel(0, 2400)
            pg.wait_for_timeout(1500)
        for img in pg.query_selector_all('[data-grid-item="true"] img'):
            s, a = img.get_attribute("src") or "", (img.get_attribute("alt") or "").strip()
            if s and a:
                alts[re.sub(r"^.*pinimg\.com/[^/]+/", "", s)] = a
    for p in pins.values():
        p["title"] = p["title"] or alts.get(re.sub(r"^.*pinimg\.com/[^/]+/", "", p["image"]), "")[:240]
    if not pins:
        raise ReadError("No pins found. The board may be private")
    return {"items": list(pins.values()), "method": "Pinterest reader", "qty_known": False}


# ------------------------------------------------------------------ any other store
TITLE = ("title", "name", "productname", "producttitle", "itemname", "itemtitle", "displayname", "product_name", "product_title")
IMAGE = ("image", "imageurl", "image_url", "img", "thumbnail", "thumbnailurl", "primaryimage", "primaryimageurl",
         "primary_image_url", "images", "imagesrc", "photo", "photourl", "picture", "media")
PRICE = ("price", "currentprice", "current_price", "formattedprice", "formatted_price", "saleprice", "listprice",
         "current_retail", "unitprice", "priceinfo", "pricing", "offers", "amount")
LINK = ("url", "producturl", "product_url", "link", "href", "canonicalurl", "pdpurl", "buy_url", "itemurl")
WANT = ("requested", "requestedquantity", "requested_quantity", "quantityrequested", "quantity_requested", "qtyrequested",
        "desiredquantity", "desired_quantity", "quantitydesired", "quantitywanted", "wantedquantity", "quantityneeded", "quantity", "qty")
GOT = ("purchased", "purchasedquantity", "purchased_quantity", "quantitypurchased", "quantity_purchased", "qtypurchased",
       "receivedquantity", "quantityreceived", "fulfilled", "quantityfulfilled", "fulfilledquantity", "reservedquantity",
       "quantityreserved", "boughtquantity", "giftedquantity")
LEFT = ("remaining", "remainingquantity", "quantityremaining", "quantity_remaining", "stillneeds", "still_needs", "neededquantity")
DONE = ("ispurchased", "is_purchased", "isfulfilled", "is_fulfilled", "isreserved", "is_reserved", "completed")
CAT = ("category", "categoryname", "category_name", "department", "departmentname")
IDK = ("id", "itemid", "item_id", "registryitemid", "registry_item_id", "listitemid", "productid", "product_id", "sku", "tcin")
NEST = ("product", "item", "gift", "productinfo", "product_details", "productdetails", "details", "offer", "genericitem", "node", "enrichment", "product_description", "attributes")


def scalar(v, kind):
    """Dig one usable value out of a field that may be a string, dict or list."""
    for _ in range(5):
        if isinstance(v, list):
            v = v[0] if v else None
        elif isinstance(v, dict):
            low = {k.lower(): x for k, x in v.items()}
            keys = {"image": ("url", "src", "href", "primary_image_url", "primaryimageurl", "thumbnailurl", "large", "medium", "small", "original", "allimages"),
                    "price": ("formatted", "formattedprice", "formatted_current_price", "pricestring", "display", "displayprice", "currentprice", "current_retail", "current", "price", "saleprice", "amount", "value", "min", "low"),
                    "text": ("name", "title", "text", "value", "label"),
                    "link": ("url", "href", "canonical")}[kind]
            v = next((low[k] for k in keys if low.get(k) not in (None, "", [], {})), None)
        else:
            break
    return v if isinstance(v, (str, int, float)) and not isinstance(v, bool) else None


def flatten(d):
    """Lower-cased fields of a record, with likely wrapper objects merged in underneath."""
    out = {}
    level = [d]
    for _ in range(3):
        nxt = []
        for o in level:
            for k, v in o.items():
                lk = k.lower()
                if lk in NEST and isinstance(v, dict):
                    nxt.append(v)
                if v not in (None, "", [], {}):
                    out.setdefault(lk, v)
        level = nxt
    return out


def pick(f, keys, kind=None):
    for k in keys:
        if k in f:
            v = scalar(f[k], kind) if kind else f[k]
            if v not in (None, ""):
                return v
    return None


def to_item(rec, base, key):
    f = flatten(rec)
    title = pick(f, TITLE, "text")
    if not isinstance(title, str) or not 3 <= len(title.strip()) <= 400:
        return None
    img = pick(f, IMAGE, "image")
    img = urljoin(base, img) if isinstance(img, str) and re.match(r"(https?:)?//|/", img) else ""
    price = price_str(pick(f, PRICE, "price"))
    if not img and not price:
        return None
    link = pick(f, LINK, "link")
    link = urljoin(base, link) if isinstance(link, str) and re.match(r"https?:|/", link) else ""
    want, got, left = (num(pick(f, k)) for k in (WANT, GOT, LEFT))
    done = pick(f, DONE)
    known = got is not None or left is not None or isinstance(done, bool)
    want = want if want is not None else (left or 1)
    if got is None:
        got = max(want - left, 0) if left is not None else (want if done is True else 0)
    rid = pick(f, IDK)
    it = make(key, uid(key, rid if isinstance(rid, (str, int)) else title), title, img, price, want, got, link, base,
              pick(f, CAT, "text") if isinstance(pick(f, CAT, "text"), str) else "")
    it["_known"] = known
    return it


def lists_in(o, path=()):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from lists_in(v, path + (k,))
    elif isinstance(o, list):
        recs = [x for x in o if isinstance(x, dict)]
        if recs:
            yield path, recs
        for v in o:
            yield from lists_in(v, path + ("*",))


REC = re.compile(r"recommend|similar|sponsor|related|trending|popular|carousel|bestsell|suggest|recently|navigation|menu|banner", re.I)


def from_json(blobs, base, key):
    """Score every list of product-like records and keep the most registry-like one."""
    groups = {}
    for n, blob in enumerate(blobs):
        for path, recs in lists_in(blob):
            good = [i for i in (to_item(r, base, key) for r in recs) if i]
            if good and len(good) >= len(recs) * 0.5:
                # Same path in another response = another page of the same list.
                groups.setdefault(path, {}).update({i["id"]: i for i in good})
    best, best_score = [], 0
    for path, items in groups.items():
        items = list(items.values())
        known = sum(i["_known"] for i in items) / len(items)
        full = sum(bool(i["image"]) + bool(i["price"]) + bool(i["url"] != base) for i in items) / (3 * len(items))
        name = ".".join(path)
        score = min(len(items), 60) ** 0.5 * (1 + 6 * known + full)
        score *= 1.8 if re.search(r"registr|gift|wish|list", name, re.I) else 1
        score *= 0.1 if REC.search(name) else 1
        if score > best_score:
            best, best_score = items, score
    if best and not any(i["_known"] for i in best) and len(best) < 2:
        return []
    return best


def json_in(page):
    for m in re.finditer(r'<script[^>]*type="application/(?:ld\+)?json"[^>]*>(.*?)</script>', page, re.S):
        try:
            yield json.loads(html.unescape(m[1]) if m[1].lstrip().startswith("&") else m[1])
        except ValueError:
            pass
    dec = json.JSONDecoder()  # window.__STATE__ = {...}
    for m in re.finditer(r"(?:window\.[\w$.]+|__[A-Z_]+__)\s*=\s*(?=[{\[])", page):
        try:
            yield dec.raw_decode(page, m.end())[0]
        except ValueError:
            pass


QTY_PATTERNS = (  # (regex, how to read it) on a card's visible text
    (re.compile(r"(\d+)\s*(?:of|/)\s*(\d+)\s*(?:purchased|bought|fulfilled|received|reserved|gifted)", re.I), lambda m: (int(m[2]), int(m[1]))),
    (re.compile(r"(?:purchased|bought|fulfilled|received)\W{0,3}(\d+)\s*(?:of|/)\s*(\d+)", re.I), lambda m: (int(m[2]), int(m[1]))),
    (re.compile(r"(\d+)\s*(?:of|/)\s*(\d+)\s*(?:still )?(?:needed|remaining|left)", re.I), lambda m: (int(m[2]), int(m[2]) - int(m[1]))),
)


def qty_from_text(t):
    for rx, fn in QTY_PATTERNS:
        m = rx.search(t)
        if m:
            return (*fn(m), True)
    want = re.search(r"(?:requested|wants?|desired|quantity|qty)\W{0,3}(\d+)", t, re.I)
    got = re.search(r"(?:purchased|bought|fulfilled|received|has)\W{0,3}(\d+)", t, re.I)
    left = re.search(r"(?:still needs?|needs|remaining|needed)\W{0,3}(\d+)|(\d+)\s*(?:still needed|remaining|left to buy)", t, re.I)
    w = int(want[1]) if want else None
    if got:
        return max(w or 1, 1), int(got[1]), True
    if left:
        n = int(left[1] or left[2])
        return max(w or n, 1), max((w or n) - n, 0), True
    if re.search(r"\b(already purchased|purchased|fulfilled|reserved|sold out of requests)\b", t, re.I):
        return w or 1, w or 1, True
    return w or 1, 0, False


DOM_JS = r"""(sel) => {
  const money = /[$£€¥]\s?\d|\d\s?(€|kr|zł)/;
  const pic = e => { const i = e.querySelector('img'); if (!i) return '';
    const s = i.currentSrc || i.src || i.dataset.src || (i.srcset||'').split(' ')[0]; return s && !s.startsWith('data:') ? s : (i.dataset.src||''); };
  const q = (e, s) => { if (!s) return null; try { return e.matches(s) ? e : e.querySelector(s) } catch { return null } };
  const txt = e => (e ? (e.innerText || e.getAttribute('alt') || '') : '').trim();
  const out = (e) => {
    const t = q(e, sel.title) || (!sel.title && (e.querySelector('h1,h2,h3,h4,h5,[class*=title i],[class*=name i],[data-test*=title i]')));
    const links = [...e.querySelectorAll('a[href]')]; if (e.matches('a[href]')) links.unshift(e);
    const long = links.map(txt).filter(s => s.length > 5 && !money.test(s)).sort((a,b)=>b.length-a.length)[0];
    const im = q(e, sel.image);
    return { title: (txt(t) || long || (e.querySelector('img')||{}).alt || '').split('\n')[0],
      image: im ? (im.currentSrc || im.src || im.dataset.src || '') : pic(e),
      price: txt(q(e, sel.price)), link: ((q(e, sel.link)||{}).href) || (links[0]||{}).href || '',
      want: txt(q(e, sel.requested)), got: txt(q(e, sel.purchased)), text: (e.innerText||'').slice(0, 1500) };
  };
  if (sel.item) { try { return [...document.querySelectorAll(sel.item)].map(out) } catch { return [] } }
  const groups = new Map();
  for (const e of document.querySelectorAll('li,article,div,section,a,tr')) {
    if (e.closest('nav,header,footer')) continue;
    const t = e.innerText || ''; if (t.length < 8 || t.length > 1500 || !money.test(t) || !e.querySelector('img')) continue;
    if (e.querySelectorAll('img').length > 8) continue;
    const key = e.parentElement ? e.tagName + '.' + [...e.classList].sort().slice(0,3).join('.') + '<' + e.parentElement.tagName + '.' + (e.parentElement.classList[0]||'') : e.tagName;
    if (!groups.has(key)) groups.set(key, []); groups.get(key).push(e);
  }
  let best = [], score = 0;
  for (const g of groups.values()) {
    const own = g.filter(e => !g.some(o => o !== e && o.contains(e)));
    const words = own.filter(e => /purchas|request|need|bought|fulfil|reserve/i.test(e.innerText)).length / own.length;
    const len = own.reduce((a,e)=>a+e.innerText.length,0) / own.length;
    const s = Math.sqrt(own.length) * (1 + 3*words) * (1 + Math.min(len,200)/1000);
    if (own.length > 1 || words) if (s > score) { best = own; score = s; }
  }
  return best.map(out);
}"""


def http_url(base, u):
    """A full http(s) address, or nothing: a page can hold javascript: and data: links too."""
    try:
        u = urljoin(base, u.strip()) if u and u.strip() else ""
    except ValueError:
        return ""
    return u if re.match(r"https?://", u, re.I) else ""


def from_dom(cards, base, key):
    items = {}
    for c in cards:
        title = c["title"].strip()
        if len(title) < 3:
            continue
        want, got, known = qty_from_text(c["text"])
        if c["want"]:
            want = num(c["want"]) or want
        if c["got"]:
            got, known = num(c["got"]) or 0, True
        it = make(key, uid(key, c["link"], title), title, http_url(base, c["image"]), price_str(c["price"]) or price_str(c["text"]) if
                  PRICE_RE.search(c["text"]) or c["price"] else "", want, got, http_url(base, c["link"]), base)
        it["_known"] = known
        items[it["id"]] = it
    return list(items.values())


def read_generic(url, selectors=None):
    key = store_of(url)[0]
    sel = {k: (selectors or {}).get(k, "") for k in ("item", "title", "price", "image", "link", "requested", "purchased")}
    blobs = []

    def on_resp(r):
        try:
            if "json" in (r.headers.get("content-type") or "") and len(blobs) < 200:
                blobs.append(r.json())
        except Exception:
            pass

    with Browser() as pg:
        pg.on("response", on_resp)
        pg.goto(url, wait_until="domcontentloaded", timeout=60000)
        pg.wait_for_timeout(3500)
        height = 0
        for _ in range(25):
            pg.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            pg.wait_for_timeout(900)
            h = pg.evaluate("document.body.scrollHeight")
            if h == height:
                break
            height = h
        page, cards = pg.content(), pg.evaluate(DOM_JS, sel)
        title = pg.title()
    dom = from_dom(cards, url, key)
    if sel["item"]:
        items, method = dom, "your selectors"
    else:
        data = from_json([*json_in(page), *blobs], url, key)
        dk, jk = any(i["_known"] for i in dom), any(i["_known"] for i in data)
        # Prefer page data; take the visible cards when only they show purchase counts.
        use_dom = not data or (dk and not jk)
        items, method = (dom, "auto-detect (page)") if use_dom else (data, "auto-detect (data)")
    if not items and re.search(r"captcha|are you a robot|access denied|unusual traffic|verify you are human", page + title, re.I):
        raise ReadError("The store blocked automatic reading. Guests can still use the store link")
    known = any(i.pop("_known") for i in items) if items else False
    for i in items:
        i.pop("_known", None)
    return {"items": items, "method": method, "qty_known": known}


READERS = {"amazon": read_amazon, "walmart": read_walmart, "pinterest": read_pinterest}


def read(source):
    url = check_url(source.get("url"))
    if source.get("reader") == "link":
        return {"items": [], "meta": {}, "method": "link only", "qty_known": False}
    key = store_of(url)[0]
    if source.get("reader") == "selectors" and (source.get("selectors") or {}).get("item"):
        res = read_generic(url, source["selectors"])
    elif key in READERS:
        res = READERS[key](url)
    else:
        res = read_generic(url)
    if not res["items"] and not (res.get("meta") or {}).get("empty"):
        raise ReadError("No items found on that page. Check that the link is the public, shareable one")
    for i in res["items"]:
        i["qty_known"] = bool(res.get("qty_known"))
    res.setdefault("meta", {})
    return res


if __name__ == "__main__":  # python -m app.scrape URL ... : try a link without touching any config
    for u in sys.argv[1:]:
        try:
            r = read({"url": u})
            need = [i for i in r["items"] if i["needed"]]
            print(f"{store_of(u)[1]}: {len(r['items'])} items, {len(need)} still needed, "
                  f"{sum(bool(i['image']) for i in r['items'])} with photos, {sum(bool(i['price']) for i in r['items'])} with prices "
                  f"[{r['method']}, purchase counts {'yes' if r['qty_known'] else 'no'}]")
        except Exception as e:
            print(f"{store_of(u)[1]}: FAILED {type(e).__name__}: {str(e)[:200]}")
