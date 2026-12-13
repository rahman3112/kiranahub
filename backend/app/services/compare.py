"""Price comparison search: one card per product with every platform's price."""
from datetime import timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.errors import ValidationError
from app.models import MarketProduct, Platform, ProductPrice
from app.pipeline.matching import name_tokens
from app.schemas import ComparisonQuery


def _price_row(p: ProductPrice, lowest: Decimal | None) -> dict:
    return {
        "platform": {"id": p.platform.id, "slug": p.platform.slug, "name": p.platform.name},
        "listed_name": p.listed_name,
        "price": f"{p.price:.2f}",
        "mrp": f"{p.mrp:.2f}" if p.mrp is not None else None,
        "discount_percent": p.discount_percent,
        "in_stock": p.in_stock,
        "delivery_minutes": p.delivery_minutes,
        "url": p.url,
        "fetched_at": p.fetched_at.replace(tzinfo=timezone.utc).isoformat(),
        "is_lowest": lowest is not None and p.in_stock and p.price == lowest,
    }


def compare(db: Session, query: ComparisonQuery) -> list[dict]:
    if query.min_price is not None and query.max_price is not None and query.min_price > query.max_price:
        raise ValidationError("min_price cannot be greater than max_price")
    products = db.scalars(select(MarketProduct).options(
        selectinload(MarketProduct.prices).selectinload(ProductPrice.platform)
    ).order_by(MarketProduct.name)).all()

    terms = name_tokens(query.q) if query.q else []
    results = []
    for product in products:
        haystack = set(name_tokens(f"{product.brand} {product.name}"))
        if terms and not all(any(word.startswith(t) for word in haystack) for t in terms):
            continue
        if query.category and product.category.lower() != query.category.lower():
            continue
        prices = sorted(product.prices, key=lambda p: (p.price, p.platform.name))
        if query.platform:
            prices = [p for p in prices if p.platform.slug == query.platform]
        if query.in_stock_only:
            prices = [p for p in prices if p.in_stock]
        if not prices:
            continue
        available = [p for p in prices if p.in_stock]
        lowest = min((p.price for p in available), default=None)
        highest = max((p.price for p in available), default=None)
        if query.min_price is not None and (lowest is None or lowest < query.min_price):
            continue
        if query.max_price is not None and (lowest is None or lowest > query.max_price):
            continue
        cheapest = next((p for p in available if p.price == lowest), None)
        results.append({
            "id": product.id, "name": product.name, "brand": product.brand, "size": product.size,
            "category": product.category, "image_url": product.image_url,
            "lowest_price": f"{lowest:.2f}" if lowest is not None else None,
            "lowest_platform": cheapest.platform.name if cheapest else None,
            "max_saving": f"{highest - lowest:.2f}" if lowest is not None and len(available) > 1 else None,
            "prices": [_price_row(p, lowest) for p in prices],
            "_relevance": sum(1 for t in terms if t in haystack),
        })

    big = Decimal("1e12")
    key = {
        "relevance": lambda r: (-r["_relevance"], r["name"]),
        "price_asc": lambda r: Decimal(r["lowest_price"]) if r["lowest_price"] else big,
        "price_desc": lambda r: -(Decimal(r["lowest_price"]) if r["lowest_price"] else -big),
        "saving_desc": lambda r: -(Decimal(r["max_saving"]) if r["max_saving"] else Decimal(0)),
    }[query.sort]
    results.sort(key=key)
    for r in results:
        r.pop("_relevance")
    return results


def list_platforms(db: Session) -> list[Platform]:
    return list(db.scalars(select(Platform).order_by(Platform.name)))


def list_market_categories(db: Session) -> list[str]:
    return sorted({c for c in db.scalars(select(MarketProduct.category)) if c})
