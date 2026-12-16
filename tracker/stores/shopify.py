from .base import Offer, Store, parse_price


class Shopify(Store):
    """Any Shopify store, through its public predictive-search endpoint."""

    def __init__(self, base_url: str, name: str):
        super().__init__()
        self.base, self.name = base_url.rstrip("/"), name

    def search(self, game):
        url = (
            f"{self.base}/search/suggest.json?q={self.q(game)}"
            "&resources[type]=product&resources[limit]=10"
        )
        data = self.get(url).json()
        products = data.get("resources", {}).get("results", {}).get("products", [])
        offers = []
        for p in products:
            price = parse_price(p.get("price") or p.get("price_min"))
            if not price:
                continue
            offers.append(Offer(
                self.name, p.get("title", ""), price,
                self.base + p.get("url", "").split("?")[0],
                in_stock=bool(p.get("available", True)),
            ))
        return offers
