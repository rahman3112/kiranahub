"""Request validation and response shapes (Pydantic)."""
from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StrictInt, field_serializer, field_validator


def _iso(value: datetime | None) -> str | None:
    return value.replace(tzinfo=timezone.utc).isoformat() if value else None


def _money(value: Decimal | None) -> str | None:
    return None if value is None else f"{value:.2f}"


class _Email(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def lower(cls, v: str) -> str:
        return v.strip().lower()


# ---------- auth ----------
class RegisterCustomer(_Email):
    name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=6, max_length=128)


class RegisterVendor(RegisterCustomer):
    store_name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=1000)


class LoginRequest(_Email):
    password: str


class VendorBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    store_name: str
    status: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str
    role: str
    vendor: VendorBrief | None = None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- catalogue ----------
class CategoryIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    slug: str


class ProductIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=2000)
    image_url: str = Field(default="", max_length=500)
    category_id: int
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    mrp: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    stock: StrictInt = Field(ge=0)


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    image_url: str | None = Field(default=None, max_length=500)
    category_id: int | None = None
    price: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    mrp: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    stock: StrictInt | None = Field(default=None, ge=0)
    is_active: bool | None = None


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: str
    image_url: str
    price: Decimal
    mrp: Decimal | None
    stock: int
    is_active: bool
    category: CategoryOut
    vendor: VendorBrief

    _p = field_serializer("price", "mrp")(lambda self, v: _money(v))


class ProductQuery(BaseModel):
    q: str | None = None
    category: str | None = None  # category slug
    vendor_id: int | None = None
    min_price: Decimal | None = Field(default=None, ge=0)
    max_price: Decimal | None = Field(default=None, ge=0)
    sort: Literal["newest", "price_asc", "price_desc", "name"] = "newest"


# ---------- orders ----------
class CartLine(BaseModel):
    product_id: int
    quantity: StrictInt = Field(ge=1, le=50)


class CheckoutIn(BaseModel):
    items: list[CartLine] = Field(min_length=1, max_length=50)
    shipping_address: str = Field(min_length=10, max_length=500)
    payment_method: Literal["cod", "mock_online"] = "cod"


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    product_id: int
    product_name: str
    quantity: int
    unit_price: Decimal
    line_total: Decimal
    _m = field_serializer("unit_price", "line_total")(lambda self, v: _money(v))


class CommissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    vendor_id: int
    vendor_order_id: int
    gross_amount: Decimal
    rate: Decimal
    commission_amount: Decimal
    payout_amount: Decimal
    settlement_status: str
    settled_at: datetime | None
    _m = field_serializer("gross_amount", "commission_amount", "payout_amount")(lambda self, v: _money(v))
    _r = field_serializer("rate")(lambda self, v: f"{v:.4f}")
    _t = field_serializer("settled_at")(lambda self, v: _iso(v))


class VendorOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    order_id: int
    status: str
    subtotal: Decimal
    vendor: VendorBrief
    items: list[OrderItemOut]
    commission: CommissionOut | None = None
    _m = field_serializer("subtotal")(lambda self, v: _money(v))


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    amount: Decimal
    method: str
    status: str
    _m = field_serializer("amount")(lambda self, v: _money(v))


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    total_amount: Decimal
    shipping_address: str
    created_at: datetime
    vendor_orders: list[VendorOrderOut]
    payment: PaymentOut | None
    _m = field_serializer("total_amount")(lambda self, v: _money(v))
    _t = field_serializer("created_at")(lambda self, v: _iso(v))


class VendorOrderForVendor(VendorOrderOut):
    customer_name: str
    shipping_address: str
    created_at: datetime
    _t2 = field_serializer("created_at")(lambda self, v: _iso(v))


class StatusUpdate(BaseModel):
    status: Literal["accepted", "shipped", "delivered", "cancelled"]


class VendorAdminOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    store_name: str
    description: str
    status: str
    commission_rate: Decimal
    created_at: datetime
    owner_name: str
    owner_email: str
    _r = field_serializer("commission_rate")(lambda self, v: f"{v:.4f}")
    _t = field_serializer("created_at")(lambda self, v: _iso(v))


class VendorDecision(BaseModel):
    status: Literal["approved", "rejected"]


# ---------- price comparison ----------
class PlatformOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    slug: str
    name: str


class PlatformPriceOut(BaseModel):
    platform: PlatformOut
    listed_name: str
    price: str
    mrp: str | None
    discount_percent: int | None
    in_stock: bool
    delivery_minutes: int | None
    url: str
    fetched_at: str
    is_lowest: bool


class ComparisonOut(BaseModel):
    id: int
    name: str
    brand: str
    size: str
    category: str
    image_url: str
    lowest_price: str | None
    lowest_platform: str | None
    max_saving: str | None
    prices: list[PlatformPriceOut]


class ComparisonQuery(BaseModel):
    q: str | None = None
    category: str | None = None
    platform: str | None = None  # only show this platform's prices
    in_stock_only: bool = False
    min_price: Decimal | None = Field(default=None, ge=0)
    max_price: Decimal | None = Field(default=None, ge=0)
    sort: Literal["relevance", "price_asc", "price_desc", "saving_desc"] = "price_asc"


class RefreshReport(BaseModel):
    started_at: str
    finished_at: str
    collectors: list[dict]
    products_upserted: int
    prices_upserted: int
