import http.server, json, threading
import pytest
from app import scrape as s

ITEMS = [{"id": n, "requestedQuantity": 2, "purchasedQuantity": n % 3,
          "product": {"title": f"Lovely gift number {n}", "price": {"formatted": f"${n}.99"},
                      "images": [{"url": f"/img/{n}.jpg"}], "url": f"/p/{n}"}} for n in range(1, 9)]
RECS = [{"id": 900 + n, "name": f"Sponsored thing {n}", "price": 10 + n, "image": "/x.jpg"} for n in range(40)]
CARD = '<li class="reg-card"><a href="/p/{n}"><img src="/i{n}.jpg" alt=""></a><h3>Card gift {n}</h3><span class="pr">£{n}2.50</span><p>{g} of 3 purchased</p></li>'
PAGES = {
    "/next": "<html><body><div>x</div><script id='a' type=\"application/json\">" + json.dumps({"props": {"registry": {"items": ITEMS}, "recommendations": RECS}}) + "</script></body></html>",
    "/xhr": "<html><body><div id=r></div><script>fetch('/api?p=1').then(r=>r.json());fetch('/api?p=2').then(r=>r.json())</script></body></html>",
    "/state": "<html><body><script>window.__STATE__ = " + json.dumps({"giftList": {"entries": ITEMS}}) + ";</script></body></html>",
    "/dom": "<html><body><nav><li><img src=x>$5 menu junk here</li></nav><ul>" + "".join(CARD.format(n=n, g=n % 4) for n in range(1, 7)) + "</ul></body></html>",
    "/custom": "<html><body>" + "".join(f'<div class=row><b class=t>Odd item {n}</b><i class=q>{n}</i><u class=b>1</u></div>' for n in range(1, 4)) + "</body></html>",
    "/empty": "<html><body><p>nothing</p></body></html>",
    "/blocked": "<html><body>Access Denied</body></html>",
}


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        if self.path.startswith("/api"):
            half = ITEMS[:4] if self.path.endswith("1") else ITEMS[4:]
            body, ct = json.dumps({"data": {"items": half}}), "application/json"
        else:
            body, ct = PAGES.get(self.path, ""), "text/html"
        self.send_response(200 if body else 404)
        self.send_header("Content-Type", ct)
        self.end_headers()
        self.wfile.write(body.encode())


@pytest.fixture(scope="module")
def base():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


@pytest.mark.parametrize("path", ["/next", "/xhr", "/state"])
def test_generic_data(base, path):
    r = s.read({"url": base + path})
    assert len(r["items"]) == 8 and r["qty_known"]
    i = next(i for i in r["items"] if i["title"].endswith("number 2"))
    assert (i["requested"], i["purchased"], i["needed"], i["price"]) == (2, 2, 0, "$2.99")
    assert i["image"] == base + "/img/2.jpg" and i["url"] == base + "/p/2" and i["buy_url"] == base + path


def test_generic_dom(base):
    r = s.read({"url": base + "/dom"})
    assert [i["title"] for i in r["items"]] == [f"Card gift {n}" for n in range(1, 7)]
    assert r["items"][1]["purchased"] == 2 and r["items"][1]["requested"] == 3 and r["items"][1]["price"] == "£22.50"


def test_selectors(base):
    r = s.read({"url": base + "/custom", "reader": "selectors",
                "selectors": {"item": ".row", "title": ".t", "requested": ".q", "purchased": ".b"}})
    assert [(i["title"], i["needed"]) for i in r["items"]] == [("Odd item 1", 0), ("Odd item 2", 1), ("Odd item 3", 2)]


@pytest.mark.parametrize("path,msg", [("/empty", "No items"), ("/blocked", "blocked")])
def test_errors(base, path, msg):
    with pytest.raises(s.ReadError, match=msg):
        s.read({"url": base + path})


def test_url_rules():
    for bad in ("file:///etc/passwd", "javascript:1", "", "amazon.com/x"):
        with pytest.raises(s.ReadError):
            s.read({"url": bad})
    assert s.store_of("https://www.amazon.co.uk/x")[0] == "amazon"
    assert s.store_of("https://notamazon.example.com/")[0] == "example"
    assert s.store_of("https://www.potterybarnkids.com/r")[1] == "Pottery Barn Kids"


@pytest.mark.parametrize("t,exp", [("1 of 4 Purchased", (4, 1, True)), ("Requested: 3 Purchased: 1", (3, 1, True)),
                                   ("Still needs 2", (2, 0, True)), ("Purchased", (1, 1, True)), ("Add to cart", (1, 0, False)),
                                   ("2 of 5 still needed", (5, 3, True))])
def test_qty(t, exp):
    assert s.qty_from_text(t) == exp


def test_amazon_registry():
    card = ('<div class="aok-float-left" id="I{0}"><div asin="B00000000{0}" itemId="it{0}" category="br-checklist-category-bath-time">'
            '<img src="https://m.media-amazon.com/images/I/a{0}._SS1_.jpg"><span>{1} of 2 Purchased</span><b>A very nice tub</b><span>$19.99</span></div></div>')
    items = s.parse_amazon("<html>" + card.format(1, 0) + card.format(2, 2), "https://www.amazon.com/baby-reg/x")
    assert [(i["needed"], i["price"], i["category"]) for i in items] == [(2, "$19.99", "Bath Time"), (0, "$19.99", "Bath Time")]


def test_amazon_wishlist():
    li = '<ul><li data-itemid="W1" class=x><a id="itemName_W1" title="Blue scarf" href="/dp/B012345678"></a><span class="a-offscreen">$5.00</span><span id="itemRequested_W1">3</span><span id="itemPurchased_W1">1</span></li></ul>'
    i, = s.parse_amazon(li, "https://www.amazon.com/hz/wishlist/ls/X")
    assert (i["title"], i["needed"], i["price"]) == ("Blue scarf", 2, "$5.00")


def test_walmart():
    d = {"a": {"itemGroups": [{"items": [{"listItemId": "L1", "requestedQuantity": 2, "receivedQuantity": 1,
         "product": {"name": "Crib &amp; more", "canonicalUrl": "/ip/1", "priceInfo": {"currentPrice": {"priceString": "$99.00"}}}}]}]}}
    r = s.parse_walmart(f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(d)}</script>', "https://www.walmart.com/registry/x")
    i, = r["items"]
    assert (i["title"], i["needed"], i["url"]) == ("Crib & more", 1, "https://www.walmart.com/ip/1")


def test_dom_drops_odd_links():
    card = lambda **k: {"title": "Nice gift", "image": "", "price": "$5", "link": "", "want": "", "got": "", "text": "$5", **k}
    base = "https://shop.example.com/r/1"
    bad, = s.from_dom([card(link="javascript:alert(1)", image="data:image/png;base64,x")], base, "x")
    assert bad["url"] == bad["buy_url"] == base and bad["image"] == ""
    ok, = s.from_dom([card(link="https://shop.example.com/p/2", image="//cdn.example.com/a.jpg")], base, "x")
    assert ok["url"] == "https://shop.example.com/p/2" and ok["image"] == "https://cdn.example.com/a.jpg"
