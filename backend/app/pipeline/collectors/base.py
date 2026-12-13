"""Common interface every price source implements."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal


@dataclass
class Listing:
    platform: str           # platform slug, e.g. "blinkit"
    name: str               # name exactly as shown on the platform
    price: Decimal
    brand: str = ""
    mrp: Decimal | None = None
    in_stock: bool = True
    delivery_minutes: int | None = None
    image_url: str = ""
    url: str = ""
    category: str = ""
    fetched_at: datetime | None = None
    extra: dict = field(default_factory=dict)


class Collector(ABC):
    """A source of listings for one platform."""

    platform: str

    @abstractmethod
    def collect(self) -> list[Listing]:
        """Return current listings. Raise an exception if the source is unavailable."""
