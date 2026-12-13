"""Public catalogue: anyone can browse; buying requires login."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import CategoryOut, ProductOut, ProductQuery
from app.services import catalog

router = APIRouter(prefix="/api", tags=["catalogue"])


@router.get("/categories", response_model=list[CategoryOut])
def categories(db: Session = Depends(get_db)):
    return catalog.list_categories(db)


@router.get("/products", response_model=list[ProductOut])
def products(query: ProductQuery = Depends(), db: Session = Depends(get_db)):
    return catalog.search_products(db, query)


@router.get("/products/{product_id}", response_model=ProductOut)
def product(product_id: int, db: Session = Depends(get_db)):
    return catalog.get_public_product(db, product_id)
