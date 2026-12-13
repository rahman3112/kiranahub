"""Administrator: vendors, categories, all products, all orders, settlements, price refresh."""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_admin
from app.models import Vendor
from app.pipeline.refresh import run_refresh
from app.schemas import (
    CategoryIn, CategoryOut, CommissionOut, OrderOut, ProductOut, ProductUpdate, RefreshReport,
    VendorAdminOut, VendorDecision,
)
from app.services import catalog, orders

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])


def _vendor_out(v: Vendor) -> VendorAdminOut:
    return VendorAdminOut.model_validate({
        **{k: getattr(v, k) for k in ("id", "store_name", "description", "status", "commission_rate", "created_at")},
        "owner_name": v.user.name, "owner_email": v.user.email,
    })


@router.get("/vendors", response_model=list[VendorAdminOut])
def vendors(db: Session = Depends(get_db)):
    return [_vendor_out(v) for v in orders.list_vendors(db)]


@router.patch("/vendors/{vendor_id}", response_model=VendorAdminOut)
def decide(vendor_id: int, data: VendorDecision, db: Session = Depends(get_db)):
    return _vendor_out(orders.decide_vendor(db, vendor_id, data.status))


@router.post("/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def add_category(data: CategoryIn, db: Session = Depends(get_db)):
    return catalog.create_category(db, data)


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(category_id: int, db: Session = Depends(get_db)):
    catalog.delete_category(db, category_id)


@router.get("/products", response_model=list[ProductOut])
def products(db: Session = Depends(get_db)):
    return catalog.admin_list_products(db)


@router.put("/products/{product_id}", response_model=ProductOut)
def edit_product(product_id: int, data: ProductUpdate, db: Session = Depends(get_db)):
    return catalog.update_product(db, catalog.get_product(db, product_id), data)


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    catalog.admin_delete_product(db, product_id)


@router.get("/orders", response_model=list[OrderOut])
def all_orders(db: Session = Depends(get_db)):
    return orders.list_all_orders(db)


@router.get("/commissions", response_model=list[CommissionOut])
def commissions(db: Session = Depends(get_db)):
    return orders.list_commissions(db)


@router.get("/settlements")
def settlements(db: Session = Depends(get_db)):
    return orders.settlement_summary(db)


@router.post("/settlements/{vendor_id}")
def settle(vendor_id: int, db: Session = Depends(get_db)):
    return orders.settle_vendor(db, vendor_id)


@router.post("/prices/refresh", response_model=RefreshReport)
def refresh_prices(db: Session = Depends(get_db)):
    return run_refresh(db)
