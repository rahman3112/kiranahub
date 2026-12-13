"""Offline collector that reads sample listings from data/sample_listings.json.

Used for the demo and tests. Each platform's entries deliberately use that platform's
own naming style, so the matching step has real work to do.
"""
import json
from decimal import Decimal
from pathlib import Path

from app.pipeline.collectors.base import Collector, Listing

DEFAULT_FILE = Path(__file__).resolve().parents[3] / "data" / "sample_listings.json"


class MockCollector(Collector):
    def __init__(self, platform: str, path: Path = DEFAULT_FILE):
        self.platform = platform
        self.path = path

    def collect(self) -> list[Listing]:
        data = json.loads(self.path.read_text(encoding="utf-8"))
        rows = data.get(self.platform, [])
        return [
            Listing(
                platform=self.platform,
                name=row["name"],
                brand=row.get("brand", ""),
                price=Decimal(str(row["price"])),
                mrp=Decimal(str(row["mrp"])) if row.get("mrp") else None,
                in_stock=row.get("in_stock", True),
                delivery_minutes=row.get("eta"),
                image_url=row.get("image", ""),
                url=row.get("url", ""),
                category=row.get("category", ""),
            )
            for row in rows
        ]
