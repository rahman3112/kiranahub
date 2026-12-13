"""Customer checkout and order history."""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_customer
from app.models import User
from app.schemas import CheckoutIn, OrderOut
from app.services import orders

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def checkout(data: CheckoutIn, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    return orders.checkout(db, user, data)


@router.get("/me", response_model=list[OrderOut])
def my_orders(user: User = Depends(require_customer), db: Session = Depends(get_db)):
    return orders.list_customer_orders(db, user)


@router.get("/{order_id}", response_model=OrderOut)
def my_order(order_id: int, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    return orders.get_customer_order(db, user, order_id)
