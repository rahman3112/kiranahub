"""Collector for a JSON product API that you are permitted to use
(an official partner/affiliate feed, a licensed data provider, or your own export).

It shows the production concerns the assignment asks about:
  * timeouts and automatic retries with exponential backoff (429 / 5xx)
  * a minimum delay between requests (rate limiting)
  * pagination until an empty page or `max_pages`
  * mapping arbitrary JSON field names onto our Listing model
It does not try to get around CAPTCHAs, logins or bot protection: if a platform
blocks automated access, the right fix is an authorised data source, not evasion.
"""
import time
from decimal import Decimal, InvalidOperation

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from app.pipeline.collectors.base import Collector, Listing


def build_session(retries: int = 3, backoff: float = 0.5) -> requests.Session:
    session = requests.Session()
    retry = Retry(total=retries, backoff_factor=backoff, status_forcelist=(429, 500, 502, 503, 504),
                  allowed_methods=("GET",), respect_retry_after_header=True)
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.mount("http://", HTTPAdapter(max_retries=retry))
    session.headers["User-Agent"] = "KiranaHub-PriceBot/1.0 (+contact: see README)"
    return session


def dig(item: dict, path: str):
    """Read a nested value such as 'pricing.selling_price'."""
    value = item
    for part in path.split("."):
        if not isinstance(value, dict):
            return None
        value = value.get(part)
    return value


def to_decimal(value) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value).replace("₹", "").replace(",", "").strip())
    except InvalidOperation:
        return None


class HttpJsonCollector(Collector):
    DEFAULT_FIELDS = {
        "items": "products", "name": "name", "brand": "brand", "price": "price", "mrp": "mrp",
        "in_stock": "in_stock", "eta": "eta_minutes", "image": "image", "url": "url",
    }

    def __init__(self, platform: str, url: str, *, params: dict | None = None, fields: dict | None = None,
                 page_param: str = "page", max_pages: int = 5, min_interval: float = 1.0,
                 timeout: float = 10.0, session: requests.Session | None = None, sleep=time.sleep):
        self.platform = platform
        self.url = url
        self.params = params or {}
        self.fields = {**self.DEFAULT_FIELDS, **(fields or {})}
        self.page_param = page_param
        self.max_pages = max_pages
        self.min_interval = min_interval
        self.timeout = timeout
        self.session = session or build_session()
        self._sleep = sleep

    def collect(self) -> list[Listing]:
        listings: list[Listing] = []
        for page in range(1, self.max_pages + 1):
            if page > 1:
                self._sleep(self.min_interval)  # be polite: rate-limit our own requests
            response = self.session.get(self.url, params={**self.params, self.page_param: page}, timeout=self.timeout)
            response.raise_for_status()
            items = dig(response.json(), self.fields["items"]) or []
            if not items:
                break
            listings.extend(filter(None, (self._to_listing(item) for item in items)))
        return listings

    def _to_listing(self, item: dict) -> Listing | None:
        name = dig(item, self.fields["name"])
        price = to_decimal(dig(item, self.fields["price"]))
        if not name or price is None:
            return None  # skip malformed rows instead of failing the whole run
        eta = dig(item, self.fields["eta"])
        return Listing(
            platform=self.platform, name=str(name).strip(), price=price,
            brand=str(dig(item, self.fields["brand"]) or ""),
            mrp=to_decimal(dig(item, self.fields["mrp"])),
            in_stock=bool(dig(item, self.fields["in_stock"]) if dig(item, self.fields["in_stock"]) is not None else True),
            delivery_minutes=int(eta) if eta is not None else None,
            image_url=str(dig(item, self.fields["image"]) or ""),
            url=str(dig(item, self.fields["url"]) or ""),
        )
