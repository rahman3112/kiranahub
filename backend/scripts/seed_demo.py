"""Demo data: admin, 3 vendors (2 approved, 1 pending), a customer, 12 products, and prices.

    python -m scripts.seed_demo
"""
from decimal import Decimal

from sqlalchemy import select

from app.database import SessionLocal
from app.main import init_db
from app.models import Category, Inventory, Product, Role, User, Vendor, VendorStatus
from app.pipeline.refresh import run_refresh
from app.security import hash_password
from app.services.catalog import slugify
from app.services.users import ensure_admin

CATEGORIES = ["Dairy", "Staples", "Snacks", "Beverages", "Household", "Fruits & Vegetables"]

VENDORS = [
    ("Ravi Kumar", "ravi@freshmart.dev", "FreshMart Hyderabad", "Daily groceries and dairy from Ameerpet.",
     VendorStatus.APPROVED, [
         ("Amul Taaza Toned Milk 500ml", "Dairy", "32.00", "34.00", 120, "amul-milk"),
         ("Amul Pasteurised Butter 100g", "Dairy", "56.00", "60.00", 40, "amul-butter"),
         ("Aashirvaad Shudh Chakki Atta 5kg", "Staples", "255.00", "299.00", 25, "aashirvaad-atta"),
         ("Tata Salt Iodised 1kg", "Staples", "26.00", "30.00", 80, "tata-salt"),
         ("Fresh Bananas (Robusta) 1kg", "Fruits & Vegetables", "48.00", None, 30, "bananas"),
         ("Mother Dairy Classic Curd 400g", "Dairy", "44.00", "45.00", 3, "curd"),
     ]),
    ("Sana Begum", "sana@dailybasket.dev", "Daily Basket", "Snacks, drinks and home care, delivered fast.",
     VendorStatus.APPROVED, [
         ("Maggi 2-Minute Masala Noodles 70g", "Snacks", "14.00", None, 200, "maggi"),
         ("Parle-G Glucose Biscuits 800g", "Snacks", "88.00", "100.00", 60, "parle-g"),
         ("Coca-Cola Soft Drink 750ml", "Beverages", "38.00", "40.00", 90, "coke"),
         ("Tata Tea Premium 500g", "Beverages", "262.00", "310.00", 35, "tata-tea"),
         ("Surf Excel Easy Wash Detergent 1kg", "Household", "130.00", "150.00", 0, "surf-excel"),
         ("Fortune Sunlite Sunflower Oil 1L", "Staples", "144.00", "175.00", 50, "fortune-oil"),
     ]),
    ("Kiran Rao", "kiran@organicroots.dev", "Organic Roots", "Organic staples (waiting for approval).",
     VendorStatus.PENDING, []),
]


def main() -> None:
    init_db()
    with SessionLocal() as db:
        ensure_admin(db, "admin@kiranahub.dev", "admin123")
        categories = {}
        for name in CATEGORIES:
            cat = db.scalar(select(Category).where(Category.slug == slugify(name)))
            if cat is None:
                cat = Category(name=name, slug=slugify(name))
                db.add(cat)
            categories[name] = cat
        db.flush()

        if not db.scalar(select(User).where(User.email == "customer@kiranahub.dev")):
            db.add(User(name="Asha Customer", email="customer@kiranahub.dev",
                        hashed_password=hash_password("customer123"), role=Role.CUSTOMER))

        for owner, email, store, desc, status, products in VENDORS:
            if db.scalar(select(User).where(User.email == email)):
                continue
            user = User(name=owner, email=email, hashed_password=hash_password("vendor123"), role=Role.VENDOR)
            user.vendor = Vendor(store_name=store, description=desc, status=status)
            db.add(user)
            db.flush()
            for name, cat, price, mrp, stock, image in products:
                product = Product(vendor_id=user.vendor.id, category_id=categories[cat].id, name=name,
                                  description=f"{name} from {store}.", image_url=f"/products/{image}.svg",
                                  price=Decimal(price), mrp=Decimal(mrp) if mrp else None)
                product.inventory = Inventory(quantity=stock)
                db.add(product)
        db.commit()
        report = run_refresh(db)
    print("Seeded. Prices refreshed:", report["prices_upserted"])
    print("Admin admin@kiranahub.dev / admin123 | Customer customer@kiranahub.dev / customer123")
    print("Vendors ravi@freshmart.dev, sana@dailybasket.dev (approved), kiran@organicroots.dev (pending) / vendor123")


if __name__ == "__main__":
    main()
