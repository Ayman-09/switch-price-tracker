import re

from .base import Offer, Store


class ZGames(Store):
    """zgames.sa (Magento + Elasticsuite autocomplete JSON)."""

    name = "ZGames"

    def search(self, game):
        url = f"https://zgames.sa/search/ajax/suggest/?q={self.q(game)}"
        items = self.get(url, headers={"X-Requested-With": "XMLHttpRequest"}).json()
        offers = []
        for it in items:
            if it.get("type") != "product":
                continue
            html = it.get("price") or ""
            m = re.search(r'data-price-amount="([\d.]+)"\s+data-price-type="finalPrice"', html)
            if not m:
                continue
            offers.append(Offer(self.name, it.get("title", ""), float(m.group(1)), it.get("url", "")))
        return offers
