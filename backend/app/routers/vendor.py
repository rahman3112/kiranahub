"""Vendor dashboard: own products, inventory and orders (approved vendors only)."""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_approved_vendor
from app.models import Vendor, VendorOrder
from app.schemas import CommissionOut, ProductIn, ProductOut, ProductUpdate, StatusUpdate, VendorOrderForVendor
from app.services import catalog, orders

router = APIRouter(prefix="/api/vendor", tags=["vendor"])


def _for_vendor(vo: VendorOrder) -> VendorOrderForVendor:
    return VendorOrderForVendor.model_validate({
        **{k: getattr(vo, k) for k in ("id", "order_id", "status", "subtotal", "vendor", "items", "commission")},
        "customer_name": vo.order.customer.name,
        "shipping_address": vo.order.shipping_address,
        "created_at": vo.order.created_at,
    })


@router.get("/products", response_model=list[ProductOut])
def my_products(vendor: Vendor = Depends(require_approved_vendor), db: Session = Depends(get_db)):
    return catalog.list_vendor_products(db, vendor)


@router.post("/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def add_product(data: ProductIn, vendor: Vendor = Depends(require_approved_vendor), db: Session = Depends(get_db)):
    return catalog.create_product(db, vendor, data)


@router.put("/products/{product_id}", response_model=ProductOut)
def edit_product(product_id: int, data: ProductUpdate, vendor: Vendor = Depends(require_approved_vendor),
                 db: Session = Depends(get_db)):
    return catalog.vendor_update_product(db, vendor, product_id, data)


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int, vendor: Vendor = Depends(require_approved_vendor), db: Session = Depends(get_db)):
    catalog.vendor_delete_product(db, vendor, product_id)


@router.get("/orders", response_model=list[VendorOrderForVendor])
def my_orders(vendor: Vendor = Depends(require_approved_vendor), db: Session = Depends(get_db)):
    return [_for_vendor(vo) for vo in orders.list_vendor_orders(db, vendor)]


@router.patch("/orders/{vendor_order_id}", response_model=VendorOrderForVendor)
def update_status(vendor_order_id: int, data: StatusUpdate, vendor: Vendor = Depends(require_approved_vendor),
                  db: Session = Depends(get_db)):
    return _for_vendor(orders.update_vendor_order_status(db, vendor, vendor_order_id, data.status))


@router.get("/earnings", response_model=list[CommissionOut])
def earnings(vendor: Vendor = Depends(require_approved_vendor), db: Session = Depends(get_db)):
    return orders.list_commissions(db, vendor.id)
