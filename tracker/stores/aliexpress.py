import json
import re

from .base import Offer, Store


class AliExpress(Store):
    """AliExpress search page, priced in SAR for delivery to Saudi Arabia.

    Prices are the listing's lowest variant price, so the cheapest variant can be a
    different edition or an accessory. Some sellers also sell reproduction cartridges.
    Check the listing before buying.
    """

    name = "AliExpress (check seller)"

    def __init__(self):
        super().__init__()
        self.delay = 9.0  # AliExpress shows a bot check after a few quick searches
        self.session.cookies.set(
            "aep_usuc_f", "site=glo&c_tp=SAR&region=SA&b_locale=en_US", domain=".aliexpress.com")

    def search(self, game):
        slug = re.sub(r"[^a-z0-9]+", "-", self.query_for(game).lower()).strip("-")
        html = self.get(f"https://www.aliexpress.com/w/wholesale-{slug}.html").text
        i = html.find('"itemList":{"content":')
        if i < 0:
            raise RuntimeError("AliExpress returned no results page (maybe a bot check)")
        items, _ = json.JSONDecoder().raw_decode(html, i + len('"itemList":{"content":'))
        offers = []
        for it in items:
            title = (it.get("title") or {}).get("displayTitle", "")
            sale = ((it.get("prices") or {}).get("salePrice") or {})
            pid = it.get("productId")
            if not (title and pid and sale.get("currencyCode") == "SAR" and sale.get("minPrice")):
                continue
            offers.append(Offer(self.name, title, float(sale["minPrice"]),
                                f"https://www.aliexpress.com/item/{pid}.html"))
        return offers
