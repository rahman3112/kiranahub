"""Parse product cards out of server-rendered HTML with BeautifulSoup.

Selectors are configuration, so the same parser works for any permitted HTML source
(e.g. a supplier's price list page). Pages that render with JavaScript can first be
rendered with Playwright (see playwright_render.py) and the resulting HTML passed here.
"""
from bs4 import BeautifulSoup

from app.pipeline.collectors.base import Collector, Listing
from app.pipeline.collectors.http_json import to_decimal

DEFAULT_SELECTORS = {
    "card": "[data-product]",
    "name": ".name",
    "price": ".price",
    "mrp": ".mrp",
    "image": "img",
    "out_of_stock": ".out-of-stock",
}


def parse_cards(html: str, platform: str, selectors: dict | None = None) -> list[Listing]:
    sel = {**DEFAULT_SELECTORS, **(selectors or {})}
    soup = BeautifulSoup(html, "html.parser")
    listings = []
    for card in soup.select(sel["card"]):
        name_el, price_el = card.select_one(sel["name"]), card.select_one(sel["price"])
        price = to_decimal(price_el.get_text()) if price_el else None
        if not name_el or price is None:
            continue
        mrp_el, img_el = card.select_one(sel["mrp"]), card.select_one(sel["image"])
        listings.append(Listing(
            platform=platform,
            name=name_el.get_text(strip=True),
            price=price,
            mrp=to_decimal(mrp_el.get_text()) if mrp_el else None,
            in_stock=card.select_one(sel["out_of_stock"]) is None,
            image_url=img_el.get("src", "") if img_el else "",
        ))
    return listings


class HtmlCardsCollector(Collector):
    def __init__(self, platform: str, fetch_html, selectors: dict | None = None):
        self.platform = platform
        self.fetch_html = fetch_html  # callable returning HTML (requests, Playwright, a file...)
        self.selectors = selectors

    def collect(self) -> list[Listing]:
        return parse_cards(self.fetch_html(), self.platform, self.selectors)
