import time

from bs4 import BeautifulSoup

from .base import Offer, Store, USD_TO_SAR, AED_TO_SAR, parse_price


class Amazon(Store):
    """Amazon search results page. Works for amazon.sa, amazon.ae and amazon.com."""

    RATES = {"SAR": 1.0, "USD": USD_TO_SAR, "AED": AED_TO_SAR}

    def __init__(self, domain="www.amazon.sa", currency="SAR", name="Amazon.sa"):
        super().__init__()
        self.domain, self.currency, self.name = domain, currency, name
        self.delay = 4.0
        if domain.endswith(".com"):
            # ask amazon.com to price for delivery to Saudi Arabia
            self.session.cookies.set("i18n-prefs", "USD", domain=".amazon.com")

    def search(self, game):
        lang = "&language=en_AE" if self.domain.endswith((".sa", ".ae")) else ""
        url = f"https://{self.domain}/s?k={self.q(game)}&i=videogames{lang}"
        # Amazon sometimes serves an empty or bot-check page; try twice.
        for attempt in range(2):
            soup = BeautifulSoup(self.get(url).text, "lxml")
            if soup.select("div[data-component-type='s-search-result']"):
                break
            if attempt == 0:
                time.sleep(8)
        else:
            captcha = soup.select_one("form[action*='validateCaptcha']")
            raise RuntimeError("Amazon showed a captcha" if captcha else "Amazon returned no results page")
        rate = self.RATES[self.currency]
        offers = []
        for card in soup.select("div[data-component-type='s-search-result']"):
            title_el = card.select_one("[data-cy='title-recipe']") or card.select_one("h2")
            price_el = card.select_one(".a-price:not(.a-text-price) .a-offscreen")
            link = card.select_one("a.a-link-normal[href*='/dp/']") or card.select_one("h2 a")
            if not (title_el and price_el and link):
                continue
            price = parse_price(price_el.get_text())
            if not price:
                continue
            href = link["href"].split("?")[0].split("/ref=")[0]
            if href.startswith("/"):
                href = f"https://{self.domain}{href}"
            offers.append(Offer(self.name, title_el.get_text(" ", strip=True), round(price * rate, 2), href))
        return offers
