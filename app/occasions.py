"""What each kind of registry starts with: wording, details to fill in, how gifts are sorted, and a matching look."""

FUNDS = ("Funds & gift cards", r"\bfund\b|gift ?card|cash gift")
KITCHEN = ("Kitchen", r"knife|knives|\bpans?\b|\bpots?\b|cook|\bbak(e|ing)|mixer|blender|toaster|kettle|coffee|cutting board|kitchen|dutch oven|skillet|utensil|air fryer")
TABLE = ("Table & bar", r"plate|bowl|\bmugs?\b|glass|flatware|dinnerware|cutlery|serv(e|ing)|wine|cocktail|decanter|napkin|tablecloth")
BED = ("Bed & bath", r"sheet|duvet|comforter|pillow|blanket|quilt|towel|bath|robe|mattress|bedding")
CLEAN = ("Cleaning & laundry", r"vacuum|laundry|\biron\b|steamer|\bmop\b|broom|hamper|trash|cleaner|detergent")
DECOR = ("Living & decor", r"lamp|\brug\b|vase|frame|candle|decor|throw|sofa|chair|table|clock|mirror|plant")
TOOLS = ("Tools & hardware", r"drill|hammer|screwdriver|tool ?(set|box|kit)|ladder|wrench|\bsaw\b|tape measure|level\b|smoke alarm|extinguisher")
OUT = ("Outdoor & garden", r"grill|patio|garden|hose|\brake\b|mower|planter|fire ?pit|bird")
TRAVEL = ("Travel & adventures", r"luggage|suitcase|travel|hotel|flight|airline|excursion|\btour\b|passport|backpack|camp|tent|cooler|hik(e|ing)")
TECH = ("Tech & gaming", r"headphone|earbud|speaker|tablet|laptop|monitor|keyboard|charger|smart ?watch|console|controller|video game|camera|\busb\b|kindle|e-?reader")
BOOKS = ("Books & music", r"\bbooks?\b|novel|cookbook|vinyl|record player|album|sheet music")
WEAR = ("Clothing & accessories", r"shirt|sweater|hoodie|jacket|coat|dress\b|jeans|pants|socks?\b|shoes?\b|sneaker|boots?\b|\bhat\b|scarf|gloves|jewelry|necklace|earring|bracelet|watch|purse|wallet|\bbag\b|pajama")
TOYS = ("Toys & games", r"\btoys?\b|lego|puzzle|board game|card game|doll|plush|stuffed|action figure|building (set|blocks)|play ?set|race ?track")
SPORT = ("Sports & outdoors", r"bike|bicycle|scooter|skate|ball\b|racket|goal\b|fitness|yoga|dumbbell|helmet|fishing|golf|swim")
CRAFT = ("Arts & crafts", r"paint|crayon|marker|craft|sketch|\bart\b|yarn|sewing|glue|clay|stickers?")
SELF = ("Beauty & self-care", r"skincare|lotion|perfume|cologne|makeup|spa\b|massage|candle|bath bomb|hair ?dryer|razor")
FOOD = ("Food & treats", r"chocolate|snack|candy|cookies?\b|tea\b|coffee beans|gift basket|sauce|cheese")

GROUPS = {  # first match wins; anything that matches nothing keeps the store's own category
    "baby": [FUNDS,
        ("For the parents", r"postpartum|maternity|nursing pad|perineal|belly band|mom\b"),
        ("Diapering", r"diaper|wipes?\b|changing (pad|table)|rash cream"),
        ("Bath & care", r"\bbath|tub\b|shampoo|lotion|towel|washcloth|thermometer|nasal|nail|groom|humidifier|health|medicine"),
        ("Feeding", r"bottle|bib\b|bibs\b|burp|breast|nursing|formula|high ?chair|pacifier|sippy|spoon|feeding|steriliz"),
        ("On the go", r"car seat|stroller|carrier|diaper bag|travel|wagon|car mirror"),
        ("Sleep & nursery", r"crib|mattress|bassinet|swaddle|sleep|monitor|sound machine|night ?light|blanket|sheet|nursery|rocker|glider|dresser|bedding|decor|furniture"),
        ("Clothing", r"onesie|bodysuit|pajama|sock|mitten|\bhat\b|outfit|romper|cloth(es|ing)|apparel|shoes?\b"),
        ("Play & books", r"\btoys?\b|book|play|rattle|teether|activity|bouncer|swing|plush|gym")],
    "home": [FUNDS, TOOLS, KITCHEN, TABLE, BED, CLEAN, OUT, TRAVEL, DECOR],
    "kid": [FUNDS, ("Baby & toddler", r"toddler|infant|baby"), CRAFT, TOYS, BOOKS, TECH, SPORT, WEAR],
    "person": [FUNDS, TECH, BOOKS, TOYS, SPORT, CRAFT, WEAR, SELF, FOOD, TRAVEL, KITCHEN, DECOR],
    "grad": [FUNDS, ("Dorm & apartment", r"dorm|twin xl|shower caddy|storage|hamper|mini fridge|microwave|bedding|sheet|towel|lamp|hanger|pillow|futon"),
        ("Desk & study", r"desk|planner|notebook|backpack|calculator|pens?\b|stapler|office"), ("Career", r"briefcase|portfolio|suit\b|\btie\b|padfolio|interview|professional"),
        KITCHEN, TECH, BOOKS, TRAVEL, WEAR],
    "pet": [("Food & treats", r"food|treats?\b|kibble|chew|bully stick|catnip"), ("Beds & crates", r"\bbed\b|crate|kennel|carrier|blanket|cat tree|condo|scratch"),
        ("Walks & collars", r"leash|collar|harness|\btag\b|poop bag|coat|sweater"), ("Toys", r"toy|ball|plush|squeak|puzzle|wand|laser"),
        ("Bowls & feeding", r"bowl|feeder|fountain|placemat"), ("Care & cleaning", r"shampoo|brush|nail|groom|litter|pad\b|pads\b|stain|odor|vacuum|gate|flea|tick")],
    "class": [("Paper & writing", r"paper|pencil|pens?\b|notebook|folder|index card|eraser|sharpener|sticky|whiteboard|dry.?erase"), CRAFT,
        ("Books", r"\bbooks?\b|reader|library"), ("Cleaning & health", r"tissue|wipes|sanitizer|soap|paper towel|band-?aid|disinfect"),
        ("Learning & games", r"game|puzzle|math|science|flash ?card|manipulative|block|stem\b|globe"), ("Tech", r"headphone|tablet|charger|laptop|projector|speaker|batter"),
        ("Room & storage", r"\bbins?\b|storage|\brug\b|shelf|cushion|chair|organizer|cart|poster|lamp"), ("Snacks", r"snack|cracker|granola|juice|water bottle")],
    "drive": [("Food & pantry", r"canned|\bcans?\b|pasta|rice|cereal|soup|peanut butter|beans|snack|formula|food"), ("Toiletries", r"shampoo|soap|tooth|deodorant|razor|tampon|pads\b|toilet paper|lotion"),
        ("Baby supplies", r"diaper|wipes|baby|infant"), ("Warm clothes & bedding", r"coat|blanket|glove|\bhat\b|sock|sleeping bag|jacket|underwear|sheet|pillow|towel"),
        ("School supplies", r"backpack|notebook|pencil|crayon|folder"), ("Cleaning & household", r"detergent|cleaner|trash bag|paper towel|bleach|dish|broom"), TOYS, ("Pet supplies", r"\bdog|\bcat\b|\bpet\b|litter|leash")],
}

SHIP = ("ship_to", "Where to send gifts", "Ships from the registry, or a P.O. box")
SIZES = ("sizes", "Sizes", "Shirt M, shoe 9")
LIKES = ("likes", "Loves", "Dinosaurs, baking, anything blue")
COLORS = ("colors", "Colors", "Sage, cream and warm wood")


def O(label, emoji, title, groups, when, fields, theme, party, message, thanks, layout="cards", subtitle="", buy=""):
    return dict(label=label, emoji=emoji, title=title, groups=groups, when=when, fields=[*fields, SHIP], theme=theme, party=party,
                message=message, thanks=thanks, layout=layout, subtitle=subtitle, buy=buy or "Buy from registry")


OCCASIONS = {
    "baby": O("Baby", "🍼", "Our Baby Registry", "baby", "Arriving", [("parents", "Parents", "Jamie & Morgan"), ("nursery", "Nursery", "Woodland, sage and cream"), ("diapers", "Diapers", "Any brand, sizes 1 and 2")],
        "nursery", "girl", "Pick anything below. Buy it through the store's registry so it gets marked off and nobody doubles up.", "Everything has been bought. Thank you for helping us get ready!", subtitle="Everything we still need, from every store."),
    "sprinkle": O("Baby sprinkle", "🌧️", "Our Baby Sprinkle", "baby", "Arriving", [("parents", "Parents", "Jamie & Morgan"), ("have", "Already have", "Crib, stroller and car seat"), ("diapers", "Diapers", "Any brand, sizes 1 and 2")],
        "lullaby", "surprise", "We kept the big things from last time, so this is a short list.", "That's everything. Thank you!", "checklist"),
    "adoption": O("Adoption", "💛", "Welcome Home Registry", "kid", "Coming home", [("child", "Welcoming", "Our new son"), ("age", "Age", "4"), SIZES, LIKES],
        "wildflower", "adoption", "We're growing our family. Here's what will help us make it feel like home.", "Everything has been bought. Thank you for the warm welcome!"),
    "wedding": O("Wedding", "💍", "Our Wedding Registry", "home", "The big day", [("couple", "Couple", "Jamie & Morgan"), ("venue", "Venue", "Riverside Hall"), COLORS],
        "linen", "wedding", "Having you there is the real gift. If you'd like to give something, here's what we'd love for our home.", "Everything has been bought. Thank you, from both of us!", "spotlight"),
    "shower": O("Bridal shower", "👰", "Bridal Shower Registry", "home", "Shower", [("honoree", "Celebrating", "Morgan"), ("host", "Hosted by", "Aunt Rosa"), COLORS],
        "wildflower", "wedding", "Help us shower the bride with things she'll use for years.", "Everything has been bought. Thank you!"),
    "honeymoon": O("Honeymoon", "🌴", "Our Honeymoon Fund", "person", "We leave", [("couple", "Couple", "Jamie & Morgan"), ("where", "Going to", "Portugal"), ("plans", "On the list", "Surf lessons and a food tour")],
        "coast", "honeymoon", "Our home is full, so we're collecting memories instead.", "The trip is covered. Thank you!", "gallery", buy="Give this"),
    "anniversary": O("Anniversary", "🥂", "Anniversary Wish List", "home", "Celebrating", [("couple", "Couple", "Jamie & Morgan"), ("years", "Years", "25"), COLORS],
        "heirloom", "anniversary", "Your company is plenty. For anyone who asked, here are a few ideas.", "Everything has been bought. Thank you!"),
    "birthday": O("Birthday", "🎂", "Birthday Wish List", "person", "Party day", [("honoree", "Birthday person", "Sam"), ("turning", "Turning", "30"), SIZES, LIKES],
        "confetti", "birthday", "Here are some ideas for anyone who asked.", "Everything has been bought. Thank you!"),
    "kids": O("Kid's birthday", "🎈", "Birthday Wish List", "kid", "Party day", [("honoree", "Birthday kid", "Riley"), ("turning", "Turning", "6"), SIZES, LIKES, ("avoid", "Please skip", "Slime and drum kits")],
        "confetti", "kids", "Thanks for asking! Here's what's on the wish list right now.", "Everything has been bought. Thank you!", "polaroid"),
    "graduation": O("Graduation", "🎓", "Graduation Wish List", "grad", "Graduation day", [("honoree", "Graduate", "Alex"), ("school", "School", "Lakeside High"), ("next", "What's next", "Studying nursing in the fall"), COLORS],
        "studio", "graduation", "Next stop: the real world. These will help.", "Everything has been bought. Thank you!"),
    "housewarming": O("Housewarming", "🏡", "Housewarming Registry", "home", "Open house", [("hosts", "Hosts", "Jamie & Morgan"), ("style", "Our style", "Mid-century, lots of plants"), COLORS],
        "evergreen", "housewarming", "We have the keys! Here's what the new place still needs.", "Everything has been bought. Come over and see it!"),
    "holiday": O("Holiday", "🎁", "Holiday Wish List", "person", "Opening day", [("honoree", "For", "The whole family"), SIZES, LIKES, ("limit", "Spending limit", "$40 each")],
        "evergreen", "holiday", "Check the list, buy it through the store, and it drops off so nobody doubles up.", "The list is done. Happy holidays!", "checklist"),
    "retirement": O("Retirement", "⛳", "Retirement Wish List", "person", "Last day", [("honoree", "Celebrating", "Pat"), ("years", "Years of work", "34"), ("next", "What's next", "Fishing, then more fishing")],
        "coast", "retirement", "No more alarm clocks. Here's what the next chapter needs.", "Everything has been bought. Thank you!"),
    "pet": O("New pet", "🐾", "New Pet Registry", "pet", "Gotcha day", [("pet", "Name", "Biscuit"), ("breed", "Breed", "Beagle mix"), ("age", "Age", "10 weeks"), ("diet", "Food and allergies", "No chicken")],
        "critter", "pet", "Someone small and furry is moving in. Here's what they'll need.", "Everything has been bought. Tail wags all around!", "polaroid"),
    "classroom": O("Classroom", "🍎", "Classroom Wish List", "class", "School starts", [("teacher", "Teacher", "Ms. Alvarez"), ("grade", "Grade", "3rd grade"), ("school", "School", "Lakeside Elementary"), ("students", "Students", "24")],
        "storybook", "classroom", "Every item goes straight to our classroom. Thank you for helping students learn.", "The class has everything it needs. Thank you!", "checklist", buy="Buy for the class"),
    "drive": O("Donation drive", "🤝", "Donation Wish List", "drive", "Needed by", [("org", "Organization", "Lakeside Community Pantry"), ("dropoff", "Drop off", "Weekdays 9 to 5 at the front desk"), ("contact", "Questions", "hello@example.org"), ("most", "Needed most", "Diapers and canned protein")],
        "desert", "drive", "Everything on this list goes to people who need it.", "Every item has been donated. Thank you!", "checklist", buy="Donate this"),
    "other": O("Something else", "🎁", "Our Gift Registry", "person", "", [("honoree", "For", "Sam"), LIKES], "nursery", "", "", "Everything has been bought. Thank you!"),
}
FIELD_KEYS = {f[0] for o in OCCASIONS.values() for f in o["fields"]}
