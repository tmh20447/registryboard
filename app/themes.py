"""Look-and-feel data: fonts, themes, layouts, occasions. Pure data, no logic."""

FONTS = {  # key: (label, css stack, file(s) as (weight, filename))
    "fraunces": ("Fraunces", "'Fraunces',Georgia,serif", [("100 900", "fraunces")]),
    "playfair": ("Playfair Display", "'Playfair Display',Georgia,serif", [("400 900", "playfair-display")]),
    "cormorant": ("Cormorant Garamond", "'Cormorant Garamond',Garamond,serif", [("500", "cormorant-garamond-latin-500-normal"), ("700", "cormorant-garamond-latin-700-normal")]),
    "baskerville": ("Libre Baskerville", "'Libre Baskerville',Baskerville,serif", [("400", "libre-baskerville-latin-400-normal"), ("700", "libre-baskerville-latin-700-normal")]),
    "dmsans": ("DM Sans", "'DM Sans',system-ui,sans-serif", [("100 1000", "dm-sans")]),
    "nunito": ("Nunito", "'Nunito',system-ui,sans-serif", [("200 1000", "nunito")]),
    "quicksand": ("Quicksand", "'Quicksand',system-ui,sans-serif", [("300 700", "quicksand")]),
    "baloo": ("Baloo 2", "'Baloo 2',system-ui,sans-serif", [("400 800", "baloo-2")]),
    "grotesk": ("Space Grotesk", "'Space Grotesk',system-ui,sans-serif", [("300 700", "space-grotesk")]),
    "caveat": ("Caveat", "'Caveat',cursive", [("400 700", "caveat")]),
}


def T(name, bg, surface, ink, muted, accent, accent_ink, accent2, line, head, body, radius, pattern):
    return dict(name=name, bg=bg, surface=surface, ink=ink, muted=muted, accent=accent, accent_ink=accent_ink,
                accent2=accent2, line=line, font_head=head, font_body=body, radius=radius, pattern=pattern)


THEMES = {
    "heirloom": T("Heirloom", "#14213a", "#1d2d4d", "#f6efe2", "#b9c2d4", "#e3b95b", "#14213a", "#f0a9b8", "#34476c", "playfair", "dmsans", 14, "stars"),
    "nursery": T("Nursery", "#eaf3f2", "#ffffff", "#24424a", "#526c73", "#2b6f7f", "#ffffff", "#f3b79c", "#cfe0df", "nunito", "nunito", 22, "dots"),
    "wildflower": T("Wildflower", "#fdf1f3", "#ffffff", "#43263a", "#7a586e", "#a8325e", "#ffffff", "#7fa36b", "#f0d3dc", "fraunces", "dmsans", 16, "petals"),
    "linen": T("Linen", "#f3f3ef", "#ffffff", "#2d312c", "#62675f", "#55624c", "#ffffff", "#b79f6c", "#dcddd4", "cormorant", "dmsans", 2, "none"),
    "midnight": T("Midnight", "#0f1024", "#1a1c3a", "#eeeefc", "#abadd4", "#9db1ff", "#0f1024", "#ffd98a", "#2f3260", "quicksand", "quicksand", 18, "stars"),
    "evergreen": T("Evergreen", "#12291f", "#1a3a2c", "#f1f5ec", "#b1c7b7", "#e7c275", "#12291f", "#e2725b", "#2d5341", "baskerville", "dmsans", 6, "snow"),
    "confetti": T("Confetti", "#ffffff", "#ffffff", "#2a1f4e", "#655b86", "#6a2fd6", "#ffffff", "#ff7a45", "#e6def7", "baloo", "nunito", 20, "confetti"),
    "coast": T("Coast", "#e8f4f8", "#ffffff", "#123c50", "#4a6b7a", "#0b6a85", "#ffffff", "#f2c078", "#c6e0e9", "dmsans", "dmsans", 12, "waves"),
    "storybook": T("Storybook", "#fff3c9", "#fffdf4", "#2b3a67", "#5a648a", "#2b3a67", "#fff3c9", "#e4572e", "#eddc9c", "caveat", "nunito", 10, "dots"),
    "studio": T("Studio", "#ffffff", "#ffffff", "#0b0b0b", "#5c5c5c", "#0b0b0b", "#ffffff", "#d7ff3e", "#0b0b0b", "grotesk", "grotesk", 0, "none"),
    "lullaby": T("Lullaby", "#efecfa", "#fbfaff", "#352c5c", "#665d8c", "#5f4bb0", "#ffffff", "#f5b8cf", "#d9d2f0", "quicksand", "nunito", 24, "clouds"),
    "desert": T("Desert", "#f6dfcf", "#fff7f1", "#4a2318", "#7d5344", "#9c3d1f", "#ffffff", "#3f7a75", "#e6c3ad", "fraunces", "dmsans", 8, "sun"),
}

COLOR_KEYS = ("bg", "surface", "ink", "muted", "accent", "accent_ink", "accent2", "line")

LAYOUTS = {
    "cards": ("Cards", "An even grid. Works for any size of list."),
    "gallery": ("Gallery", "Big photos in staggered columns."),
    "shelves": ("Shelves", "One sideways-scrolling row per category."),
    "checklist": ("Checklist", "Compact rows, best for long lists."),
    "spotlight": ("Spotlight", "Most-wanted gifts large, the rest small."),
    "polaroid": ("Polaroid", "Scattered instant photos."),
}

HEADERS = {
    "centered": ("Centered", "Mark, title and countdown in the middle."),
    "banner": ("Banner", "Slim bar with everything on one line."),
    "split": ("Split", "Title on one side, your photo on the other."),
    "cover": ("Cover", "Your photo behind the title."),
}

MARKS = {"ring": "Ring", "crest": "Crest", "stacked": "Stacked", "script": "Script", "block": "Block", "wreath": "Wreath"}

OCCASIONS = {  # key: label, default title, badge, emoji, groups
    "baby": ("Baby", "Our Baby Registry", "", "🍼", "baby"),
    "wedding": ("Wedding", "Our Wedding Registry", "", "💍", "home"),
    "birthday": ("Birthday", "Birthday Wish List", "", "🎂", None),
    "housewarming": ("Housewarming", "Housewarming Registry", "", "🏡", "home"),
    "graduation": ("Graduation", "Graduation Wish List", "", "🎓", None),
    "holiday": ("Holiday", "Holiday Wish List", "", "🎁", None),
    "other": ("Something else", "Our Gift Registry", "", "🎁", None),
}

# First match wins. Items that match nothing keep the store's own category.
GROUPS = {
    "baby": [
        ("Funds & gift cards", r"\bfund\b|gift card"),
        ("For the parents", r"postpartum|maternity|nursing pad|perineal|belly band|mom\b"),
        ("Diapering", r"diaper|wipes?\b|changing (pad|table)|rash cream"),
        ("Bath & care", r"\bbath|tub\b|shampoo|lotion|towel|washcloth|thermometer|nasal|nail|groom|humidifier|health|medicine"),
        ("Feeding", r"bottle|bib\b|bibs\b|burp|breast|nursing|formula|high ?chair|pacifier|sippy|spoon|feeding|steriliz"),
        ("On the go", r"car seat|stroller|carrier|diaper bag|travel|wagon|car mirror"),
        ("Sleep & nursery", r"crib|mattress|bassinet|swaddle|sleep|monitor|sound machine|night ?light|blanket|sheet|nursery|rocker|glider|dresser|bedding|decor|furniture"),
        ("Clothing", r"onesie|bodysuit|pajama|sock|mitten|\bhat\b|outfit|romper|cloth(es|ing)|apparel|shoes?\b"),
        ("Play & books", r"\btoys?\b|book|play|rattle|teether|activity|bouncer|swing|plush|gym"),
    ],
    "home": [
        ("Funds & gift cards", r"\bfund\b|gift card"),
        ("Kitchen", r"knife|knives|pan\b|pans\b|\bpots?\b|cook|bak(e|ing)|mixer|blender|toaster|kettle|coffee|cutting board|kitchen|dutch oven|skillet|utensil|air fryer"),
        ("Table & bar", r"plate|bowl|\bmugs?\b|glass|flatware|dinnerware|cutlery|serv(e|ing)|wine|cocktail|decanter|napkin|tablecloth"),
        ("Bed & bath", r"sheet|duvet|comforter|pillow|blanket|quilt|towel|bath|robe|mattress|bedding"),
        ("Cleaning & laundry", r"vacuum|laundry|iron\b|steamer|mop\b|broom|hamper|trash"),
        ("Living & decor", r"lamp|rug\b|vase|frame|candle|decor|throw|sofa|chair|table|clock|mirror|plant"),
        ("Outdoor & travel", r"grill|patio|garden|luggage|suitcase|camp|cooler|tent"),
    ],
}


def font_css(prefix):
    out = []
    for label, _, files in FONTS.values():
        for weight, f in files:
            out.append(f"@font-face{{font-family:'{label}';font-weight:{weight};font-display:swap;src:url({prefix}{f}.woff2) format('woff2')}}")
    return "\n".join(out)
