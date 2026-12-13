import os

os.environ.setdefault("BCRYPT_ROUNDS", "4")
os.environ.setdefault("DATABASE_URL", "sqlite:///./test-bootstrap.db")

from decimal import Decimal  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.database import Base, get_db, make_engine  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import Category, Inventory, Product, Role, User, Vendor, VendorStatus  # noqa: E402
from app.security import create_access_token, hash_password  # noqa: E402


@pytest.fixture
def db(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture
def client(db):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)


def make_user(db, email, role=Role.CUSTOMER, name="Test User"):
    user = User(name=name, email=email, hashed_password=hash_password("secret123"), role=role)
    db.add(user)
    db.commit()
    return user


def auth(user):
    return {"Authorization": f"Bearer {create_access_token(user.id, user.role)}"}


def make_vendor(db, email, store, status=VendorStatus.APPROVED, rate="0.10"):
    user = make_user(db, email, Role.VENDOR, name=store + " owner")
    user.vendor = Vendor(store_name=store, status=status, commission_rate=Decimal(rate))
    db.commit()
    return user


@pytest.fixture
def category(db):
    cat = Category(name="Dairy", slug="dairy")
    db.add(cat)
    db.commit()
    return cat


@pytest.fixture
def customer(db):
    return make_user(db, "customer@test.dev")


@pytest.fixture
def admin(db):
    return make_user(db, "admin@test.dev", Role.ADMIN, name="Admin")


@pytest.fixture
def vendor_a(db):
    return make_vendor(db, "a@test.dev", "Store A")


@pytest.fixture
def vendor_b(db):
    return make_vendor(db, "b@test.dev", "Store B", rate="0.15")


def make_product(db, vendor_user, category, name="Milk 500ml", price="30.00", stock=10, active=True):
    product = Product(vendor_id=vendor_user.vendor.id, category_id=category.id, name=name,
                      price=Decimal(price), is_active=active)
    product.inventory = Inventory(quantity=stock)
    db.add(product)
    db.commit()
    return product
