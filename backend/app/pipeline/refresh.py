"""Price refresh job: run every collector, match listings to products, upsert prices.

Run once:        python -m app.pipeline.refresh
Run on schedule: python -m app.pipeline.refresh --loop        (every PRICE_REFRESH_SECONDS)
or call it from cron / a hosted scheduler. One failing source never stops the others.
"""
import argparse
import logging
import time
from datetime import timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import MarketProduct, Platform, ProductPrice, utc_now
from app.pipeline.collectors.base import Collector, Listing
from app.pipeline.collectors.mock import MockCollector
from app.pipeline.matching import extract_size, find_fuzzy_match, match_key

log = logging.getLogger("kiranahub.refresh")

PLATFORMS = {
    "blinkit": ("Blinkit", "https://blinkit.com"),
    "zepto": ("Zepto", "https://www.zeptonow.com"),
    "instamart": ("Swiggy Instamart", "https://www.swiggy.com/instamart"),
}


def default_collectors() -> list[Collector]:
    """Demo uses the offline sample feed. Swap in HttpJsonCollector / HtmlCardsCollector
    pointed at an authorised data source for real prices."""
    return [MockCollector(slug) for slug in PLATFORMS]


def ensure_platforms(db: Session) -> dict[str, Platform]:
    existing = {p.slug: p for p in db.scalars(select(Platform))}
    for slug, (name, url) in PLATFORMS.items():
        if slug not in existing:
            existing[slug] = Platform(slug=slug, name=name, base_url=url)
            db.add(existing[slug])
    db.flush()
    return existing


def _clean_display_name(listing: Listing) -> str:
    return listing.name.replace("(", "").replace(")", "").strip()


def upsert_listings(db: Session, listings: list[Listing]) -> tuple[int, int]:
    platforms = ensure_platforms(db)
    products = {p.match_key: p for p in db.scalars(select(MarketProduct))}
    names = {k: p.name for k, p in products.items()}
    new_products = prices = 0
    now = utc_now()
    for listing in listings:
        platform = platforms.get(listing.platform)
        if platform is None:
            log.warning("Unknown platform %s, skipping", listing.platform)
            continue
        key = match_key(listing.name, listing.brand)
        if key not in products:
            fuzzy = find_fuzzy_match(key, listing.name, names)
            if fuzzy:
                key = fuzzy
        product = products.get(key)
        if product is None:
            product = MarketProduct(match_key=key, name=_clean_display_name(listing), brand=listing.brand,
                                    size=extract_size(listing.name), category=listing.category,
                                    image_url=listing.image_url)
            db.add(product)
            db.flush()
            products[key], names[key] = product, product.name
            new_products += 1
        if not product.image_url and listing.image_url:
            product.image_url = listing.image_url
        if not product.category and listing.category:
            product.category = listing.category

        price = db.scalar(select(ProductPrice).where(ProductPrice.market_product_id == product.id,
                                                     ProductPrice.platform_id == platform.id))
        if price is None:
            price = ProductPrice(market_product_id=product.id, platform_id=platform.id)
            db.add(price)
        price.listed_name = listing.name
        price.price = listing.price
        price.mrp = listing.mrp
        price.in_stock = listing.in_stock
        price.delivery_minutes = listing.delivery_minutes
        price.url = listing.url
        price.fetched_at = listing.fetched_at or now
        prices += 1
    db.commit()
    return new_products, prices


def run_refresh(db: Session, collectors: list[Collector] | None = None) -> dict:
    started = utc_now()
    report = []
    all_listings: list[Listing] = []
    for collector in collectors or default_collectors():
        try:
            listings = collector.collect()
            all_listings.extend(listings)
            report.append({"platform": collector.platform, "status": "ok", "listings": len(listings)})
        except Exception as exc:  # one broken source must not stop the others
            log.exception("Collector %s failed", collector.platform)
            report.append({"platform": collector.platform, "status": "error", "error": str(exc)[:200]})
    new_products, prices = upsert_listings(db, all_listings)
    return {
        "started_at": started.replace(tzinfo=timezone.utc).isoformat(),
        "finished_at": utc_now().replace(tzinfo=timezone.utc).isoformat(),
        "collectors": report,
        "products_upserted": new_products,
        "prices_upserted": prices,
    }


def main() -> None:  # pragma: no cover - CLI wrapper
    from app.config import settings
    from app.database import SessionLocal
    from app.main import init_db

    parser = argparse.ArgumentParser(description="Refresh platform prices")
    parser.add_argument("--loop", action="store_true", help="keep running every PRICE_REFRESH_SECONDS")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    init_db()
    while True:
        with SessionLocal() as db:
            log.info("Refresh finished: %s", run_refresh(db))
        if not args.loop:
            break
        time.sleep(settings.price_refresh_seconds)


if __name__ == "__main__":  # pragma: no cover
    main()
