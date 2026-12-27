"""Sample gifts, shown only when DEMO=1 and no registry has been added."""
import time
from . import themes

ROWS = {
    "baby": [("Convertible crib in warm oak", "🛏️", 289, "Sleep & nursery", 1, 0, 1), ("Infant car seat with base", "🚗", 219.99, "On the go", 1, 0, 1), ("Muslin swaddles, set of four", "🧣", 34, "Sleep & nursery", 2, 1, 0),
             ("Slow-flow bottle starter set", "🍼", 42.5, "Feeding", 2, 0, 0), ("Board book bundle", "📚", 27, "Play & books", 1, 0, 0), ("Wooden stacking rings", "🧸", 18, "Play & books", 1, 0, 0),
             ("Soft hooded towels", "🛁", 24, "Bath & care", 3, 1, 0), ("Folding bath tub", "🫧", 39, "Bath & care", 1, 0, 0), ("Newborn diapers, big box", "📦", 46, "Diapering", 3, 0, 0),
             ("Organic cotton onesies", "👶", 29, "Clothing", 2, 0, 0), ("Knit hat and mittens", "🧶", 16, "Clothing", 1, 0, 0), ("Everyday stroller", "🛒", 349, "On the go", 1, 0, 0), ("Night light with sounds", "🌙", 59, "Sleep & nursery", 1, 1, 0)],
    "home": [("Enameled dutch oven, 5.5 qt", "🍲", 249, "Kitchen", 1, 0, 1), ("Chef's knife", "🔪", 98, "Kitchen", 1, 0, 0), ("Stand mixer", "🥣", 379, "Kitchen", 1, 0, 1), ("Everyday wine glasses", "🍷", 48, "Table & bar", 2, 1, 0),
             ("Stoneware dinner plates", "🍽️", 72, "Table & bar", 8, 3, 0), ("Linen duvet cover", "🛏️", 189, "Bed & bath", 1, 0, 0), ("Turkish towels", "🧖", 36, "Bed & bath", 4, 0, 0), ("Brass table lamp", "💡", 129, "Living & decor", 1, 0, 0),
             ("Olive tree in a clay pot", "🌿", 85, "Living & decor", 1, 0, 0), ("Weekend cooler", "🧊", 110, "Outdoor & travel", 1, 0, 0), ("Coffee grinder", "☕", 99, "Kitchen", 1, 1, 0)],
}


def items(cfg):
    kind = themes.OCCASIONS[cfg["occasion"]][4] or "home"
    names = [("Amazon", "#ff9900"), ("Target", "#cc0000"), ("Corner Shop", "#555555")]
    stores = [{"key": str(n), "name": s, "color": c, "url": "#", "count": 0} for n, (s, c) in enumerate(names)]
    out = []
    for n, (t, e, p, g, want, got, must) in enumerate(ROWS[kind]):
        s = stores[n % 3]
        s["count"] += got < want
        out.append({"id": f"demo:{n}", "title": t, "image": "", "emoji": e, "price": f"${p:,.2f}", "value": p, "group": g, "requested": want, "purchased": got,
                    "needed": want - got, "must_have": bool(must), "group_gift": p > 300, "source": s["key"], "store_name": s["name"], "color": s["color"],
                    "url": "#", "buy_url": "#", "qty_known": True})
    return out, [], stores, time.time() - 600
