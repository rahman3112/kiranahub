"""Checkout with vendor-wise order splitting, commissions and settlement."""
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload, selectinload

from app.errors import ForbiddenError, NotFoundError, ValidationError
from app.models import (
    Commission, Inventory, Order, OrderItem, OrderStatus, Payment, Product, User, Vendor,
    VendorOrder, VendorStatus, utc_now,
)
from app.schemas import CheckoutIn

CENT = Decimal("0.01")


def _money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def split_commission(gross: Decimal, rate: Decimal) -> tuple[Decimal, Decimal]:
    """Returns (platform commission, vendor payout). They always add up to the gross amount."""
    commission = _money(gross * rate)
    return commission, gross - commission


def checkout(db: Session, customer: User, data: CheckoutIn) -> Order:
    # Merge duplicate lines for the same product.
    quantities: dict[int, int] = defaultdict(int)
    for line in data.items:
        quantities[line.product_id] += line.quantity

    products = {p.id: p for p in db.scalars(
        select(Product).options(joinedload(Product.vendor), joinedload(Product.inventory))
        .where(Product.id.in_(quantities))
    ).unique()}

    for product_id, qty in quantities.items():
        product = products.get(product_id)
        if product is None or not product.is_active or product.vendor.status != VendorStatus.APPROVED:
            raise ValidationError(f"Product {product_id} is not available")

    # Reserve stock with guarded UPDATEs: a row only changes if enough stock is left,
    # so two customers buying the last units at the same time cannot oversell.
    for product_id, qty in quantities.items():
        result = db.execute(
            update(Inventory)
            .where(Inventory.product_id == product_id, Inventory.quantity >= qty)
            .values(quantity=Inventory.quantity - qty)
        )
        if result.rowcount != 1:
            db.rollback()
            product = products[product_id]
            db.refresh(product.inventory)
            raise ValidationError(f"Only {product.inventory.quantity} left of '{product.name}'")

    order = Order(customer_id=customer.id, shipping_address=data.shipping_address.strip(), total_amount=Decimal("0"))
    db.add(order)

    by_vendor: dict[int, list[Product]] = defaultdict(list)
    for product_id in quantities:
        by_vendor[products[product_id].vendor_id].append(products[product_id])

    total = Decimal("0")
    for vendor_id, vendor_products in by_vendor.items():
        vendor = vendor_products[0].vendor
        vendor_order = VendorOrder(vendor_id=vendor_id, status=OrderStatus.PLACED, subtotal=Decimal("0"))
        order.vendor_orders.append(vendor_order)
        subtotal = Decimal("0")
        for product in vendor_products:
            qty = quantities[product.id]
            line_total = _money(product.price * qty)
            vendor_order.items.append(OrderItem(
                order=order, product_id=product.id, product_name=product.name,
                quantity=qty, unit_price=product.price, line_total=line_total,
            ))
            subtotal += line_total
        vendor_order.subtotal = subtotal
        commission, payout = split_commission(subtotal, vendor.commission_rate)
        vendor_order.commission = Commission(
            vendor_id=vendor_id, gross_amount=subtotal, rate=vendor.commission_rate,
            commission_amount=commission, payout_amount=payout,
        )
        total += subtotal

    order.total_amount = total
    order.payment = Payment(
        amount=total, method=data.payment_method,
        status="paid" if data.payment_method == "mock_online" else "pending",
    )
    db.commit()
    return get_order(db, order.id)


def _order_query():
    return select(Order).options(
        selectinload(Order.vendor_orders).selectinload(VendorOrder.items),
        selectinload(Order.vendor_orders).joinedload(VendorOrder.vendor),
        selectinload(Order.vendor_orders).joinedload(VendorOrder.commission),
        joinedload(Order.payment),
        joinedload(Order.customer),
    )


def get_order(db: Session, order_id: int) -> Order:
    order = db.scalar(_order_query().where(Order.id == order_id))
    if order is None:
        raise NotFoundError("Order not found")
    return order


def get_customer_order(db: Session, customer: User, order_id: int) -> Order:
    order = get_order(db, order_id)
    if order.customer_id != customer.id:
        raise NotFoundError("Order not found")
    return order


def list_customer_orders(db: Session, customer: User) -> list[Order]:
    return list(db.scalars(_order_query().where(Order.customer_id == customer.id)
                           .order_by(Order.created_at.desc(), Order.id.desc())).unique())


def list_all_orders(db: Session) -> list[Order]:
    return list(db.scalars(_order_query().order_by(Order.created_at.desc(), Order.id.desc())).unique())


def _vendor_order_query():
    return select(VendorOrder).options(
        selectinload(VendorOrder.items), joinedload(VendorOrder.vendor), joinedload(VendorOrder.commission),
        joinedload(VendorOrder.order).joinedload(Order.customer),
    )


def list_vendor_orders(db: Session, vendor: Vendor) -> list[VendorOrder]:
    return list(db.scalars(_vendor_order_query().where(VendorOrder.vendor_id == vendor.id)
                           .order_by(VendorOrder.id.desc())).unique())


def update_vendor_order_status(db: Session, vendor: Vendor, vendor_order_id: int, new_status: str) -> VendorOrder:
    vendor_order = db.scalar(_vendor_order_query().where(VendorOrder.id == vendor_order_id))
    if vendor_order is None:
        raise NotFoundError("Order not found")
    if vendor_order.vendor_id != vendor.id:
        raise ForbiddenError("You can only update your own orders")
    allowed = OrderStatus.FLOW[vendor_order.status]
    if new_status not in allowed:
        raise ValidationError(f"Cannot change status from '{vendor_order.status}' to '{new_status}'")

    vendor_order.status = new_status
    if new_status == OrderStatus.CANCELLED:
        # Give the stock back and cancel the vendor's payout for this part of the order.
        for item in vendor_order.items:
            db.execute(update(Inventory).where(Inventory.product_id == item.product_id)
                       .values(quantity=Inventory.quantity + item.quantity))
        vendor_order.commission.settlement_status = "void"
    db.commit()
    return db.scalar(_vendor_order_query().where(VendorOrder.id == vendor_order_id))


# ---------- settlement ----------
def list_commissions(db: Session, vendor_id: int | None = None) -> list[Commission]:
    stmt = select(Commission).order_by(Commission.id.desc())
    if vendor_id is not None:
        stmt = stmt.where(Commission.vendor_id == vendor_id)
    return list(db.scalars(stmt))


def settlement_summary(db: Session) -> list[dict]:
    """Per vendor: what the platform earned and what is owed to / already paid to the vendor."""
    rows: dict[int, dict] = {}
    for c in db.scalars(select(Commission).options(joinedload(Commission.vendor))):
        if c.settlement_status == "void":
            continue
        row = rows.setdefault(c.vendor_id, {
            "vendor_id": c.vendor_id, "store_name": c.vendor.store_name,
            "gross": Decimal("0"), "commission": Decimal("0"), "payout_pending": Decimal("0"),
            "payout_settled": Decimal("0"),
        })
        row["gross"] += c.gross_amount
        row["commission"] += c.commission_amount
        key = "payout_settled" if c.settlement_status == "settled" else "payout_pending"
        row[key] += c.payout_amount
    return [{k: (f"{v:.2f}" if isinstance(v, Decimal) else v) for k, v in r.items()} for r in rows.values()]


def settle_vendor(db: Session, vendor_id: int) -> dict:
    """Pay out every pending commission whose vendor order has been delivered."""
    if db.get(Vendor, vendor_id) is None:
        raise NotFoundError("Vendor not found")
    due = list(db.scalars(
        select(Commission).join(Commission.vendor_order)
        .where(Commission.vendor_id == vendor_id, Commission.settlement_status == "pending",
               VendorOrder.status == OrderStatus.DELIVERED)
    ))
    if not due:
        raise ValidationError("Nothing to settle: no delivered orders with pending payouts")
    now = utc_now()
    for commission in due:
        commission.settlement_status = "settled"
        commission.settled_at = now
    db.commit()
    return {"vendor_id": vendor_id, "settled_count": len(due),
            "amount_paid": f"{sum((c.payout_amount for c in due), Decimal('0')):.2f}"}


# ---------- vendors (admin) ----------
def list_vendors(db: Session) -> list[Vendor]:
    return list(db.scalars(select(Vendor).options(joinedload(Vendor.user)).order_by(Vendor.created_at.desc(), Vendor.id.desc())))


def decide_vendor(db: Session, vendor_id: int, status: str) -> Vendor:
    vendor = db.scalar(select(Vendor).options(joinedload(Vendor.user)).where(Vendor.id == vendor_id))
    if vendor is None:
        raise NotFoundError("Vendor not found")
    vendor.status = status
    db.commit()
    return vendor
