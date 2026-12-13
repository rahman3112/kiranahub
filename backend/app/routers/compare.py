"""Public price comparison across quick-commerce platforms."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import ComparisonOut, ComparisonQuery, PlatformOut
from app.services import compare

router = APIRouter(prefix="/api/compare", tags=["price comparison"])


@router.get("", response_model=list[ComparisonOut])
def search(query: ComparisonQuery = Depends(), db: Session = Depends(get_db)):
    return compare.compare(db, query)


@router.get("/platforms", response_model=list[PlatformOut])
def platforms(db: Session = Depends(get_db)):
    return compare.list_platforms(db)


@router.get("/categories", response_model=list[str])
def categories(db: Session = Depends(get_db)):
    return compare.list_market_categories(db)
