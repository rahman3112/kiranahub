"""Registration, login and admin seeding."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import AuthenticationError, ConflictError
from app.models import Role, User, Vendor, VendorStatus
from app.schemas import RegisterCustomer, RegisterVendor
from app.security import hash_password, verify_password


def _ensure_email_free(db: Session, email: str) -> None:
    if db.scalar(select(User).where(User.email == email)):
        raise ConflictError("Email is already registered")


def register_customer(db: Session, data: RegisterCustomer) -> User:
    _ensure_email_free(db, data.email)
    user = User(name=data.name.strip(), email=data.email,
                hashed_password=hash_password(data.password), role=Role.CUSTOMER)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def register_vendor(db: Session, data: RegisterVendor) -> User:
    """Vendors start as 'pending' and can sell only after an admin approves them."""
    _ensure_email_free(db, data.email)
    store_name = data.store_name.strip()
    if db.scalar(select(Vendor).where(Vendor.store_name == store_name)):
        raise ConflictError("Store name is already taken")
    user = User(name=data.name.strip(), email=data.email,
                hashed_password=hash_password(data.password), role=Role.VENDOR)
    user.vendor = Vendor(store_name=store_name, description=data.description.strip(),
                         status=VendorStatus.PENDING)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(password, user.hashed_password):
        raise AuthenticationError("Invalid email or password")
    return user


def ensure_admin(db: Session, email: str | None, password: str | None) -> User | None:
    if not email or not password:
        return None
    email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(name="Administrator", email=email, hashed_password=hash_password(password), role=Role.ADMIN)
        db.add(user)
    else:
        user.role = Role.ADMIN
    db.commit()
    db.refresh(user)
    return user
