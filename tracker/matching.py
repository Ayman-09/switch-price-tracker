"""Decide whether a store's product title is the physical game we are tracking."""
import re
import unicodedata

# Words that mean the listing is not a boxed game for the console.
NOT_PHYSICAL = [
    "digital", "download", "code in box", "code-in-a-box", "e-shop", "eshop", "voucher",
    "gift card", "dlc", "season pass", "expansion pass", "membership", "subscription",
    "amiibo", "guide", "strategy guide", "artbook", "art book", "soundtrack", "vinyl",
    "case", "skin", "sticker", "controller", "joy-con", "joycon", "console", "bundle",
    "headset", "charger", "keychain", "figure", "plush", "poster", "t-shirt", "mug",
    "ps4", "ps5", "playstation", "xbox", "pc ", "steam", "card set", "cards", "trading card",
    "renewed", "refurbished", "pre-owned", "preowned", "used", "nfc", "series", "figure", "upgrade pack",
]

STOP_WORDS = {"the", "of", "a", "and", "for", "nintendo", "switch", "edition", "+", "-", ":"}


def normalize(text: str) -> str:
    text = re.sub(r"[\u2122\u00ae\u00a9]", "", text)  # drop ™ ® © before NFKD turns ™ into "TM"
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = text.lower().replace("&", " and ")
    text = re.sub(r"[^a-z0-9\-+ ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def keywords_for(game: dict) -> list[str]:
    if game.get("keywords"):
        return [normalize(str(k)) for k in game["keywords"]]
    return [w for w in normalize(game["name"]).split() if w not in STOP_WORDS]


def is_switch2_title(title: str) -> bool:
    t = normalize(title)
    return bool(re.search(r"switch ?2|switch two|nintendo switch 2 edition|ns2", t))


def matches(game: dict, product_title: str) -> bool:
    t = " " + normalize(product_title) + " "
    words = set(t.split())

    if "switch" not in t and "ns2" not in t:
        return False
    for bad in NOT_PHYSICAL:
        if (" " + bad + " ") in t or (len(bad) > 4 and bad in t):
            return False
    for bad in game.get("exclude", []):
        if normalize(bad) in t:
            return False

    for kw in keywords_for(game):
        # numbers and short words must match as whole words, longer ones as substrings
        if len(kw) <= 3 or kw.isdigit():
            if kw not in words:
                return False
        elif kw not in t:
            return False

    wants_switch2 = game.get("platform") == "switch2"
    return is_switch2_title(product_title) == wants_switch2
