from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import LoginRequest, RegisterCustomer, RegisterVendor, TokenOut, UserOut
from app.security import create_access_token
from app.services import users

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _token(user: User) -> TokenOut:
    return TokenOut(access_token=create_access_token(user.id, user.role), user=UserOut.model_validate(user))


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register_customer(data: RegisterCustomer, db: Session = Depends(get_db)):
    return _token(users.register_customer(db, data))


@router.post("/register-vendor", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register_vendor(data: RegisterVendor, db: Session = Depends(get_db)):
    return _token(users.register_vendor(db, data))


@router.post("/login", response_model=TokenOut)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    return _token(users.authenticate(db, data.email, data.password))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
