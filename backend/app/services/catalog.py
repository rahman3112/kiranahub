"""Categories and marketplace products."""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.errors import ConflictError, ForbiddenError, NotFoundError, ValidationError
from app.models import Category, Inventory, Product, Vendor, VendorStatus
from app.schemas import CategoryIn, ProductIn, ProductQuery, ProductUpdate


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


# ---------- categories ----------
def list_categories(db: Session) -> list[Category]:
    return list(db.scalars(select(Category).order_by(Category.name)))


def create_category(db: Session, data: CategoryIn) -> Category:
    name = data.name.strip()
    slug = slugify(name)
    if db.scalar(select(Category).where(Category.slug == slug)):
        raise ConflictError(f"Category '{name}' already exists")
    category = Category(name=name, slug=slug)
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def delete_category(db: Session, category_id: int) -> None:
    category = db.get(Category, category_id)
    if category is None:
        raise NotFoundError("Category not found")
    if db.scalar(select(Product.id).where(Product.category_id == category_id).limit(1)):
        raise ConflictError("Category still has products; move or delete them first")
    db.delete(category)
    db.commit()


def _get_category(db: Session, category_id: int) -> Category:
    category = db.get(Category, category_id)
    if category is None:
        raise ValidationError("Category does not exist")
    return category


# ---------- products ----------
def _product_query():
    return select(Product).options(
        joinedload(Product.vendor), joinedload(Product.category), joinedload(Product.inventory)
    )


def search_products(db: Session, query: ProductQuery) -> list[Product]:
    """Public catalogue: only active products from approved vendors."""
    if query.min_price is not None and query.max_price is not None and query.min_price > query.max_price:
        raise ValidationError("min_price cannot be greater than max_price")
    stmt = (_product_query().join(Product.vendor).join(Product.category)
            .where(Product.is_active.is_(True), Vendor.status == VendorStatus.APPROVED))
    if query.q:
        term = f"%{query.q.strip()}%"
        stmt = stmt.where(Product.name.ilike(term) | Product.description.ilike(term))
    if query.category:
        stmt = stmt.where(Category.slug == query.category)
    if query.vendor_id:
        stmt = stmt.where(Product.vendor_id == query.vendor_id)
    if query.min_price is not None:
        stmt = stmt.where(Product.price >= query.min_price)
    if query.max_price is not None:
        stmt = stmt.where(Product.price <= query.max_price)
    order = {
        "newest": [Product.created_at.desc(), Product.id.desc()],
        "price_asc": [Product.price.asc(), Product.id],
        "price_desc": [Product.price.desc(), Product.id],
        "name": [Product.name.asc()],
    }[query.sort]
    return list(db.scalars(stmt.order_by(*order)).unique())


def get_public_product(db: Session, product_id: int) -> Product:
    product = db.scalar(_product_query().where(Product.id == product_id))
    if product is None or not product.is_active or product.vendor.status != VendorStatus.APPROVED:
        raise NotFoundError("Product not found")
    return product


def get_product(db: Session, product_id: int) -> Product:
    product = db.scalar(_product_query().where(Product.id == product_id))
    if product is None:
        raise NotFoundError("Product not found")
    return product


def list_vendor_products(db: Session, vendor: Vendor) -> list[Product]:
    return list(db.scalars(_product_query().where(Product.vendor_id == vendor.id)
                           .order_by(Product.created_at.desc(), Product.id.desc())).unique())


def _check_mrp(price, mrp) -> None:
    if mrp is not None and price is not None and mrp < price:
        raise ValidationError("MRP cannot be lower than the selling price")


def create_product(db: Session, vendor: Vendor, data: ProductIn) -> Product:
    _get_category(db, data.category_id)
    _check_mrp(data.price, data.mrp)
    product = Product(vendor_id=vendor.id, category_id=data.category_id, name=data.name.strip(),
                      description=data.description.strip(), image_url=data.image_url.strip(),
                      price=data.price, mrp=data.mrp)
    product.inventory = Inventory(quantity=data.stock)
    db.add(product)
    db.commit()
    return get_product(db, product.id)


def _owned_product(db: Session, vendor: Vendor, product_id: int) -> Product:
    product = get_product(db, product_id)
    if product.vendor_id != vendor.id:
        raise ForbiddenError("You can only manage your own products")
    return product


def update_product(db: Session, product: Product, data: ProductUpdate) -> Product:
    changes = data.model_dump(exclude_unset=True, exclude_none=True)
    if "category_id" in changes:
        _get_category(db, changes["category_id"])
    _check_mrp(changes.get("price", product.price), changes.get("mrp", product.mrp))
    stock = changes.pop("stock", None)
    for field, value in changes.items():
        setattr(product, field, value.strip() if isinstance(value, str) else value)
    if stock is not None:
        product.inventory.quantity = stock
    db.commit()
    return get_product(db, product.id)


def vendor_update_product(db: Session, vendor: Vendor, product_id: int, data: ProductUpdate) -> Product:
    return update_product(db, _owned_product(db, vendor, product_id), data)


def vendor_delete_product(db: Session, vendor: Vendor, product_id: int) -> None:
    _delete(db, _owned_product(db, vendor, product_id))


def admin_list_products(db: Session) -> list[Product]:
    return list(db.scalars(_product_query().order_by(Product.created_at.desc(), Product.id.desc())).unique())


def admin_delete_product(db: Session, product_id: int) -> None:
    _delete(db, get_product(db, product_id))


def _delete(db: Session, product: Product) -> None:
    """Products that appear in past orders are hidden instead of deleted, so order history stays intact."""
    from app.models import OrderItem
    if db.scalar(select(OrderItem.id).where(OrderItem.product_id == product.id).limit(1)):
        product.is_active = False
    else:
        db.delete(product)
    db.commit()
