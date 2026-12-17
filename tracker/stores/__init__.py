from .amazon import Amazon
from .aliexpress import AliExpress
from .zgames import ZGames


def all_stores():
    # Stores tested Dec 2026. Noon, Extra, Jarir, Geekay, Ubuy, Desertcart, Play-Asia and
    # Newegg block automated requests (Cloudflare / Akamai bot protection), and
    # virginmegastore.sa no longer runs an online shop, so they are not included.
    return [
        Amazon("www.amazon.sa", "SAR", "Amazon.sa"),
        Amazon("www.amazon.ae", "AED", "Amazon.ae"),
        Amazon("www.amazon.com", "USD", "Amazon.com (US, shipping extra)"),
        ZGames(),
        AliExpress(),
    ]
